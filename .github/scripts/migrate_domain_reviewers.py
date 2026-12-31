#!/usr/bin/env python3
"""Safely migrate untouched `waiting-on-reviewer` PRs to the domain-scoped reviewer table.

Safety guarantees:
- Dry-run by default (pass `--apply` to execute GitHub mutations).
- Requires unambiguous `new-task` + `waiting-on-reviewer` labels and explicitly rejects
  any PR carrying protected/conflicting labels (`task-fix`, `infra`, `design-todo`,
  `waiting-on-author`, `v0.2-candidate`, `ready-to-merge`).
- NEVER touches Drafts or PRs with truncated GraphQL review/comment/thread histories
  (fails closed whenever `pageInfo.hasNextPage` is True).
- NEVER reassigns a `0/2` PR with ANY non-author human review, comment, or review thread.
- For `1/2` approved PRs (strictly 1 eligible approval, zero current `CHANGES_REQUESTED`,
  zero third-party human discussion): NEVER disturbs the 1st approval; only replaces
  unengaged out-of-domain 2nd `requested_reviewers` (unless `--skip-stage2` is set).
- Re-fetches and revalidates every PR immediately before mutating; skips any PR whose
  head, draft state, labels, reviewers, or engagement changed since planning.
- Adds & verifies the new reviewer BEFORE removing the old reviewer so a failed POST
  never leaves a PR unassigned; intentional empty holds explicitly reconcile sticky cards.
- Fails closed on capped reviewers (`[max_workload]`) if cumulative closed-PR accounting
  is incomplete or hits cap.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import tomllib
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
REVIEWERS_CONFIG = REPO_ROOT / ".github" / "reviewers.toml"
BOT_LOGINS = {"github-actions", "github-actions[bot]", "copilot-pull-request-reviewer", "copilot"}
ELIGIBLE_ASSOCIATIONS = {"OWNER", "MEMBER", "COLLABORATOR"}
PROTECTED_LABELS = {"task-fix", "infra", "design-todo", "waiting-on-author", "v0.2-candidate", "ready-to-merge"}

PR_FIELDS_GQL = """
  number
  state
  title
  isDraft
  headRefOid
  author { login }
  labels(first: 25) { pageInfo { hasNextPage } nodes { name } }
  files(first: 30) { nodes { path } }
  reviewRequests(first: 20) { pageInfo { hasNextPage } nodes { requestedReviewer { ... on User { login } } } }
  reviews(first: 100) {
    pageInfo { hasNextPage }
    nodes { author { login __typename } authorAssociation state commit { oid } }
  }
  comments(first: 100) {
    pageInfo { hasNextPage }
    nodes { author { login __typename } }
  }
  reviewThreads(first: 100) {
    pageInfo { hasNextPage }
    nodes {
      comments(first: 20) {
        pageInfo { hasNextPage }
        nodes { author { login __typename } }
      }
    }
  }
"""


def load_config() -> dict:
    return tomllib.loads(REVIEWERS_CONFIG.read_text(encoding="utf-8"))


def configured_roster_low(cfg: dict) -> set[str]:
    handles: set[str] = set()
    for u in cfg.get("default") or []:
        if str(u).strip():
            handles.add(str(u).strip().lower())
    for pool in (cfg.get("categories") or {}).values():
        for u in pool or []:
            if str(u).strip():
                handles.add(str(u).strip().lower())
    for pool in (cfg.get("domains") or {}).values():
        for u in pool or []:
            if str(u).strip():
                handles.add(str(u).strip().lower())
    for u in cfg.get("merge_maintainers") or []:
        if str(u).strip():
            handles.add(str(u).strip().lower())
    return handles


def gh_api(endpoint: str, *, method: str = "GET", payload: dict | None = None):
    cmd = ["gh", "api", endpoint, "--method", method]
    stdin_text = None
    if payload is not None:
        cmd.extend(["--input", "-"])
        stdin_text = json.dumps(payload)
    proc = subprocess.run(cmd, input=stdin_text, text=True, capture_output=True, check=True)
    out = proc.stdout.strip()
    return json.loads(out) if out else None


def fetch_open_prs(repo: str) -> tuple[list[dict], bool]:
    owner, name = repo.split("/", 1)
    query = f"""
    query($owner: String!, $name: String!, $cursor: String) {{
      repository(owner: $owner, name: $name) {{
        openPrs: pullRequests(states: OPEN, first: 100, after: $cursor) {{
          pageInfo {{ hasNextPage endCursor }}
          nodes {{
            {PR_FIELDS_GQL}
          }}
        }}
      }}
    }}
    """
    nodes: list[dict] = []
    cursor: str | None = None
    for _ in range(10):
        cmd = ["gh", "api", "graphql", "-f", f"query={query}", "-f", f"owner={owner}", "-f", f"name={name}"]
        if cursor:
            cmd.extend(["-f", f"cursor={cursor}"])
        proc = subprocess.run(cmd, text=True, capture_output=True, check=True)
        res = json.loads(proc.stdout)
        conn = res["data"]["repository"]["openPrs"]
        nodes.extend(conn["nodes"])
        pi = conn["pageInfo"]
        if not pi["hasNextPage"] or not pi["endCursor"]:
            return nodes, True
        cursor = pi["endCursor"]
    return nodes, False


def fetch_single_pr(repo: str, pr_number: int) -> dict | None:
    owner, name = repo.split("/", 1)
    query = f"""
    query($owner: String!, $name: String!, $num: Int!) {{
      repository(owner: $owner, name: $name) {{
        pullRequest(number: $num) {{
          {PR_FIELDS_GQL}
        }}
      }}
    }}
    """
    cmd = [
        "gh", "api", "graphql",
        "-f", f"query={query}",
        "-f", f"owner={owner}",
        "-f", f"name={name}",
        "-F", f"num={pr_number}",
    ]
    proc = subprocess.run(cmd, text=True, capture_output=True, check=True)
    res = json.loads(proc.stdout)
    return (((res or {}).get("data") or {}).get("repository") or {}).get("pullRequest")


def fetch_closed_decisive_counts(repo: str, roster_low: set[str]) -> tuple[Counter, bool]:
    """Count closed/merged non-infra/non-design-todo PRs reviewed per capped reviewer.

    Returns `(counts, is_complete)`. Callers MUST fail closed for capped reviewers when
    `is_complete` is False.
    """
    owner, name = repo.split("/", 1)
    query = """
    query($owner: String!, $name: String!, $cursor: String) {
      repository(owner: $owner, name: $name) {
        closedPrs: pullRequests(states: [CLOSED, MERGED], first: 100, after: $cursor) {
          pageInfo { hasNextPage endCursor }
          nodes {
            author { login }
            labels(first: 15) { nodes { name } }
            reviews(first: 100) { pageInfo { hasNextPage } nodes { author { login } state } }
          }
        }
      }
    }
    """
    counts: Counter = Counter()
    cursor: str | None = None
    try:
        for _ in range(30):
            cmd = ["gh", "api", "graphql", "-f", f"query={query}", "-f", f"owner={owner}", "-f", f"name={name}"]
            if cursor:
                cmd.extend(["-f", f"cursor={cursor}"])
            proc = subprocess.run(cmd, text=True, capture_output=True, check=True)
            res = json.loads(proc.stdout)
            conn = (((res or {}).get("data") or {}).get("repository") or {}).get("closedPrs")
            if not isinstance(conn, dict):
                return Counter(), False
            for pr in conn.get("nodes") or []:
                lbls = {str(l.get("name") or "") for l in ((pr.get("labels") or {}).get("nodes") or [])}
                if "infra" in lbls or "design-todo" in lbls:
                    continue
                author_low = str(((pr.get("author") or {}).get("login")) or "").lower()
                if (((pr.get("reviews") or {}).get("pageInfo") or {}).get("hasNextPage")):
                    return Counter(), False
                seen: set[str] = set()
                for rv in (pr.get("reviews") or {}).get("nodes") or []:
                    u = str(((rv.get("author") or {}).get("login")) or "").lower()
                    if u in roster_low and u != author_low and rv.get("state") in {"APPROVED", "CHANGES_REQUESTED"}:
                        seen.add(u)
                for u in seen:
                    counts[u] += 1
            pi = conn.get("pageInfo") or {}
            if not pi.get("hasNextPage") or not pi.get("endCursor"):
                return counts, True
            cursor = pi["endCursor"]
    except Exception:
        return Counter(), False
    return Counter(), False


def is_known_bot_or_author(author_obj: dict | None, pr_author: str) -> bool:
    """Return True ONLY when the author is unambiguously the PR author or a known bot.

    Missing/deleted author identities (`author is None` or blank login) return False so
    unknown participation conservatively locks the PR from automatic reassignment.
    """
    if not isinstance(author_obj, dict):
        return False
    t = str(author_obj.get("__typename") or "")
    u = str(author_obj.get("login") or "").strip().lower()
    if not u:
        return False
    if t == "Bot" or u.endswith("[bot]") or u in BOT_LOGINS:
        return True
    return u == pr_author.lower()


def is_human_other(author_obj: dict | None, pr_author: str) -> bool:
    return not is_known_bot_or_author(author_obj, pr_author)


def extract_domain(pr: dict) -> str:
    for f in ((pr.get("files") or {}).get("nodes") or []):
        p = str((f or {}).get("path") or "")
        segs = p.split("/")
        if len(segs) >= 3 and segs[0] == "tasks":
            return segs[1].split("-")[0].lower()
    return "unknown"


def _has_truncated_history(pr: dict) -> bool:
    for key in ("labels", "reviewRequests", "reviews", "comments", "reviewThreads"):
        pi = ((pr.get(key) or {}).get("pageInfo") or {})
        if pi.get("hasNextPage"):
            return True
    for th in ((pr.get("reviewThreads") or {}).get("nodes") or []):
        if (((th or {}).get("comments") or {}).get("pageInfo") or {}).get("hasNextPage"):
            return True
    return False


def inspect_pr(pr: dict, *, domains: dict[str, list[str]], roster_low: set[str], skip_stage2: bool = False) -> dict:
    """Classify a single PR snapshot into a deterministic lock reason or reassignment target."""
    if pr.get("state") not in (None, "OPEN"):
        return {"kind": "locked", "reason": "not_open"}
    if pr.get("isDraft"):
        return {"kind": "locked", "reason": "draft"}

    lbls = {str(l.get("name") or "") for l in ((pr.get("labels") or {}).get("nodes") or [])}
    author = str(((pr.get("author") or {}).get("login")) or "")
    head = str(pr.get("headRefOid") or "")
    reqs = [
        str(((r or {}).get("requestedReviewer") or {}).get("login") or "")
        for r in ((pr.get("reviewRequests") or {}).get("nodes") or [])
        if ((r or {}).get("requestedReviewer") or {}).get("login")
    ]
    human_reviews = [r for r in ((pr.get("reviews") or {}).get("nodes") or []) if isinstance(r, dict) and is_human_other(r.get("author"), author)]
    human_comments = [c for c in ((pr.get("comments") or {}).get("nodes") or []) if isinstance(c, dict) and is_human_other(c.get("author"), author)]
    thread_humans: set[str] = set()
    has_unknown_author = any(not ((r.get("author") or {}).get("login")) for r in human_reviews) or any(
        not ((c.get("author") or {}).get("login")) for c in human_comments
    )
    for th in ((pr.get("reviewThreads") or {}).get("nodes") or []):
        for c in (((th or {}).get("comments") or {}).get("nodes") or []):
            if isinstance(c, dict) and is_human_other(c.get("author"), author):
                login = str(((c.get("author") or {}).get("login")) or "").strip().lower()
                if login:
                    thread_humans.add(login)
                else:
                    has_unknown_author = True

    decisive_humans_low = {
        str((rv.get("author") or {}).get("login") or "").lower()
        for rv in human_reviews
        if rv.get("state") in {"APPROVED", "CHANGES_REQUESTED"}
    }
    base_meta = {
        "number": pr["number"],
        "title": str(pr.get("title") or ""),
        "head": head,
        "labels": sorted(lbls),
        "author": author,
        "old_reviewers": reqs,
        "decisive_humans_low": decisive_humans_low,
        "counts_toward_load": ("infra" not in lbls and "design-todo" not in lbls),
    }

    if "infra" in lbls or "design-todo" in lbls:
        return {**base_meta, "kind": "locked", "reason": "infra_or_design"}
    if lbls & PROTECTED_LABELS:
        return {**base_meta, "kind": "locked", "reason": "protected_label"}
    if "new-task" not in lbls or "waiting-on-reviewer" not in lbls:
        return {**base_meta, "kind": "locked", "reason": "other_queue_state"}
    if _has_truncated_history(pr):
        return {**base_meta, "kind": "locked", "reason": "truncated_history"}
    if has_unknown_author:
        return {**base_meta, "kind": "locked", "reason": "unknown_participant"}

    dom = extract_domain(pr)
    dom_pool = domains.get(dom) or []
    dom_low = {u.lower() for u in dom_pool}
    if not dom_pool:
        return {**base_meta, "kind": "locked", "reason": "unknown_domain"}

    all_engaged_low: set[str] = set(thread_humans)
    latest_eligible_head: dict[str, tuple[str, str]] = {}
    for rv in human_reviews:
        login = str((rv.get("author") or {}).get("login") or "")
        low = login.lower()
        all_engaged_low.add(low)
        assoc = str(rv.get("authorAssociation") or "").upper()
        if low not in roster_low and assoc not in ELIGIBLE_ASSOCIATIONS:
            continue
        st = str(rv.get("state") or "")
        oid = str(((rv.get("commit") or {}).get("oid")) or "")
        if st not in {"APPROVED", "CHANGES_REQUESTED", "DISMISSED"}:
            continue
        if st == "DISMISSED" or (head and oid != head):
            latest_eligible_head.pop(low, None)
        else:
            latest_eligible_head[low] = (login, st)
    for cm in human_comments:
        low = str((cm.get("author") or {}).get("login") or "").lower()
        if low:
            all_engaged_low.add(low)

    approvers = [u for u, st in latest_eligible_head.values() if st == "APPROVED"]
    approvers_low = {u.lower() for u in approvers}
    has_changes_requested = any(st == "CHANGES_REQUESTED" for _, st in latest_eligible_head.values())

    if has_changes_requested:
        return {**base_meta, "kind": "locked", "reason": "changes_requested"}

    if len(approvers) >= 2:
        return {**base_meta, "kind": "locked", "reason": "already_2_of_2"}

    if len(approvers) == 1:
        # Stage 2 safety: lock if ANY third-party human (other than the sole approver) participated,
        # OR if any current requested reviewer is already in-domain or already engaged.
        third_party_engaged = all_engaged_low - approvers_low
        if (
            not skip_stage2
            and not third_party_engaged
            and reqs
            and all((r.lower() not in dom_low) and (r.lower() not in all_engaged_low) for r in reqs)
        ):
            return {
                **base_meta,
                "kind": "target",
                "stage": "stage2_retarget",
                "domain": dom,
                "approvers": approvers,
            }
        return {**base_meta, "kind": "locked", "reason": "stage2_locked"}

    if all_engaged_low:
        return {**base_meta, "kind": "locked", "reason": "stage1_in_discussion"}

    return {
        **base_meta,
        "kind": "target",
        "stage": "stage1_untouched",
        "domain": dom,
        "approvers": [],
    }


def plan_migration(
    prs: list[dict],
    *,
    cfg: dict,
    closed_counts: Counter,
    closed_complete: bool,
    open_complete: bool = True,
    skip_stage2: bool = False,
) -> tuple[list[dict], Counter, Counter, Counter, Counter, Counter]:
    domains: dict[str, list[str]] = {
        k: [str(u).strip() for u in (v or []) if str(u).strip()]
        for k, v in (cfg.get("domains") or {}).items()
    }
    caps: dict[str, int] = {
        str(k).strip().lower(): int(v)
        for k, v in (cfg.get("max_workload") or {}).items()
        if str(k).strip() and not isinstance(v, bool)
    }
    roster_low = configured_roster_low(cfg)
    accounting_complete = closed_complete and open_complete

    locked_pending: Counter = Counter()
    capped_open_engaged: Counter = Counter()
    locked_counts: Counter = Counter()
    stage1_targets: list[dict] = []
    stage2_targets: list[dict] = []

    for pr in prs:
        info = inspect_pr(pr, domains=domains, roster_low=roster_low, skip_stage2=skip_stage2)
        if info["kind"] == "locked":
            locked_counts[info["reason"]] += 1
            if info.get("counts_toward_load"):
                for r in info.get("old_reviewers") or []:
                    locked_pending[r.lower()] += 1
                reqs_low = {r.lower() for r in (info.get("old_reviewers") or [])}
                dec_low = info.get("decisive_humans_low") or set()
                for u_cap in caps:
                    if u_cap in reqs_low or u_cap in dec_low:
                        capped_open_engaged[u_cap] += 1
        elif info["stage"] == "stage2_retarget":
            stage2_targets.append(info)
            apprs_low = {a.lower() for a in info["approvers"]}
            for u_cap in caps:
                if u_cap in apprs_low:
                    capped_open_engaged[u_cap] += 1
        else:
            stage1_targets.append(info)

    sim_pending: Counter = Counter(locked_pending)
    sim_capped_cum: Counter = Counter({u: closed_counts[u] + capped_open_engaged[u] for u in caps})
    added_stage1: Counter = Counter()
    added_stage2: Counter = Counter()
    plan: list[dict] = []

    def pick_for(item: dict) -> tuple[bool, str | None]:
        """Return `(should_mutate, chosen_reviewer)`.

        When cumulative accounting is incomplete for a domain containing a capped reviewer,
        preserve existing assignments (`should_mutate=False`) rather than stripping a valid
        capped assignment or over-assigning.
        """
        dom = item["domain"]
        pool = domains.get(dom) or []
        pool_low = {u.lower() for u in pool}
        if not accounting_complete and (pool_low & set(caps.keys())):
            old_low = {r.lower() for r in item["old_reviewers"]}
            if old_low & pool_low:
                return False, None
        excl = {item["author"].lower()} | {a.lower() for a in item["approvers"]}
        cands = []
        for u in pool:
            low = u.lower()
            if low in excl:
                continue
            if low in caps:
                # Fail closed whenever cumulative cap accounting is incomplete or at cap.
                if not accounting_complete or sim_capped_cum[low] >= caps[low]:
                    continue
            cands.append(u)
        if not cands:
            if not accounting_complete and (pool_low & set(caps.keys())):
                return False, None
            return True, None
        chosen = min(
            cands,
            key=lambda u: (
                sim_pending[u.lower()],
                int(hashlib.sha256(f"{dom}:{item['number']}:{u.lower()}".encode()).hexdigest(), 16),
            ),
        )
        return True, chosen

    for item in sorted(stage2_targets, key=lambda x: x["number"]):
        should_mutate, chosen = pick_for(item)
        if not should_mutate:
            continue
        if chosen:
            sim_pending[chosen.lower()] += 1
            added_stage2[chosen.lower()] += 1
            if chosen.lower() in caps:
                sim_capped_cum[chosen.lower()] += 1
        old_low = {r.lower() for r in item["old_reviewers"]}
        new_list = [chosen] if chosen else []
        if old_low != {r.lower() for r in new_list}:
            plan.append({
                "number": item["number"],
                "title": item["title"],
                "domain": item["domain"],
                "stage": item["stage"],
                "head": item["head"],
                "labels": item["labels"],
                "author": item["author"],
                "approvers": item["approvers"],
                "old_reviewers": item["old_reviewers"],
                "new_reviewers": new_list,
            })

    for item in sorted(stage1_targets, key=lambda x: x["number"]):
        should_mutate, chosen = pick_for(item)
        if not should_mutate:
            continue
        if chosen:
            sim_pending[chosen.lower()] += 1
            added_stage1[chosen.lower()] += 1
            if chosen.lower() in caps:
                sim_capped_cum[chosen.lower()] += 1
        old_low = {r.lower() for r in item["old_reviewers"]}
        new_list = [chosen] if chosen else []
        if old_low != {r.lower() for r in new_list}:
            plan.append({
                "number": item["number"],
                "title": item["title"],
                "domain": item["domain"],
                "stage": item["stage"],
                "head": item["head"],
                "labels": item["labels"],
                "author": item["author"],
                "approvers": item["approvers"],
                "old_reviewers": item["old_reviewers"],
                "new_reviewers": new_list,
            })

    return plan, locked_counts, locked_pending, added_stage1, added_stage2, sim_pending


def fetch_live_open_engaged_count(repo: str, capped_low: set[str]) -> tuple[Counter, bool]:
    """Re-fetch live open-PR engagement counts for capped reviewers so concurrent runs stay visible."""
    if not capped_low:
        return Counter(), True
    owner, name = repo.split("/", 1)
    query = """
    query($owner: String!, $name: String!, $cursor: String) {
      repository(owner: $owner, name: $name) {
        openPrs: pullRequests(states: OPEN, first: 100, after: $cursor) {
          pageInfo { hasNextPage endCursor }
          nodes {
            isDraft
            author { login }
            labels(first: 15) { nodes { name } }
            reviewRequests(first: 10) { nodes { requestedReviewer { ... on User { login } } } }
            reviews(first: 100) { pageInfo { hasNextPage } nodes { author { login } state } }
          }
        }
      }
    }
    """
    counts: Counter = Counter()
    cursor: str | None = None
    try:
        for _ in range(10):
            cmd = ["gh", "api", "graphql", "-f", f"query={query}", "-f", f"owner={owner}", "-f", f"name={name}"]
            if cursor:
                cmd.extend(["-f", f"cursor={cursor}"])
            proc = subprocess.run(cmd, text=True, capture_output=True, check=True)
            res = json.loads(proc.stdout)
            conn = (((res or {}).get("data") or {}).get("repository") or {}).get("openPrs")
            if not isinstance(conn, dict):
                return Counter(), False
            for pr in conn.get("nodes") or []:
                if not isinstance(pr, dict) or pr.get("isDraft"):
                    continue
                lbls = {str(l.get("name") or "") for l in ((pr.get("labels") or {}).get("nodes") or [])}
                if "infra" in lbls or "design-todo" in lbls:
                    continue
                if (((pr.get("reviews") or {}).get("pageInfo") or {}).get("hasNextPage")):
                    return Counter(), False
                author_low = str(((pr.get("author") or {}).get("login")) or "").lower()
                engaged: set[str] = set()
                for rr in ((pr.get("reviewRequests") or {}).get("nodes") or []):
                    u = str(((rr or {}).get("requestedReviewer") or {}).get("login") or "").lower()
                    if u in capped_low and u != author_low:
                        engaged.add(u)
                for rv in ((pr.get("reviews") or {}).get("nodes") or []):
                    u = str(((rv or {}).get("author") or {}).get("login") or "").lower()
                    if u in capped_low and u != author_low and rv.get("state") in {"APPROVED", "CHANGES_REQUESTED"}:
                        engaged.add(u)
                for u in engaged:
                    counts[u] += 1
            pi = conn.get("pageInfo") or {}
            if not pi.get("hasNextPage") or not pi.get("endCursor"):
                return counts, True
            cursor = pi["endCursor"]
    except Exception:
        return Counter(), False
    return Counter(), False


def apply_plan(
    repo: str,
    plan: list[dict],
    *,
    cfg: dict,
    initial_capped_cum: Counter,
    accounting_complete: bool,
    closed_capped_counts: Counter | None = None,
    skip_stage2: bool = False,
    sync_cards: bool = False,
) -> tuple[int, int, int]:
    """Execute planned reviewer reassignments with live per-PR revalidation and add-before-remove safety."""
    domains: dict[str, list[str]] = {
        k: [str(u).strip() for u in (v or []) if str(u).strip()]
        for k, v in (cfg.get("domains") or {}).items()
    }
    caps: dict[str, int] = {
        str(k).strip().lower(): int(v)
        for k, v in (cfg.get("max_workload") or {}).items()
        if str(k).strip() and not isinstance(v, bool)
    }
    roster_low = configured_roster_low(cfg)
    live_capped_cum = Counter(initial_capped_cum)
    sync_script = REPO_ROOT / ".github" / "scripts" / "sync_pr_queue.py"

    succeeded = 0
    skipped = 0
    failed = 0

    # Execute PRs that release a capped reviewer FIRST so capped slots are freed before
    # assigning that capped reviewer to new domain PRs (never transiently exceeding cap).
    def _exec_order(item: dict) -> tuple[int, int]:
        old_low = {r.lower() for r in item["old_reviewers"]}
        new_low = {r.lower() for r in item["new_reviewers"]}
        releases_capped = bool((old_low - new_low) & set(caps.keys()))
        adds_capped = bool((new_low - old_low) & set(caps.keys()))
        if releases_capped and not adds_capped:
            bucket = 0
        elif not adds_capped:
            bucket = 1
        else:
            bucket = 2
        return (bucket, item["number"])

    ordered_plan = sorted(plan, key=_exec_order)

    for idx, p in enumerate(ordered_plan, 1):
        num = p["number"]
        old_revs = p["old_reviewers"]
        new_revs = p["new_reviewers"]
        print(f"[{idx}/{len(ordered_plan)}] PR #{num} ({p['stage']}): {old_revs} -> {new_revs}")
        try:
            # 1. Re-fetch and revalidate live PR state right before mutating.
            fresh = fetch_single_pr(repo, num)
            if not isinstance(fresh, dict):
                print(f"  SKIP PR #{num}: could not re-fetch PR.")
                skipped += 1
                continue
            live_info = inspect_pr(fresh, domains=domains, roster_low=roster_low, skip_stage2=skip_stage2)
            if live_info["kind"] != "target" or live_info["stage"] != p["stage"]:
                print(f"  SKIP PR #{num}: state changed ({live_info.get('reason') or live_info.get('stage')}).")
                skipped += 1
                continue
            if (
                live_info["head"] != p["head"]
                or set(live_info["labels"]) != set(p["labels"])
                or {r.lower() for r in live_info["old_reviewers"]} != {r.lower() for r in old_revs}
                or {a.lower() for a in live_info["approvers"]} != {a.lower() for a in p["approvers"]}
            ):
                print(f"  SKIP PR #{num}: head, labels, reviewers, or approvals drifted since planning.")
                skipped += 1
                continue

            to_add = [r for r in new_revs if r.lower() not in {o.lower() for o in old_revs}]
            to_remove = [r for r in old_revs if r.lower() not in {n.lower() for n in new_revs}]

            # 2. Live cap guard before adding any capped reviewer (refresh live open-PR engagement
            #    when `closed_capped_counts` is supplied so concurrent Actions assignments stay visible).
            cap_blocked = False
            adding_capped = [r.lower() for r in to_add if r.lower() in caps]
            if adding_capped and closed_capped_counts is not None:
                live_open, live_ok = fetch_live_open_engaged_count(repo, set(adding_capped))
                if not live_ok:
                    print(f"  SKIP PR #{num}: could not verify live open-PR cap count.")
                    skipped += 1
                    continue
                for low in adding_capped:
                    live_capped_cum[low] = max(live_capped_cum[low], closed_capped_counts[low] + live_open[low])
            for r in to_add:
                low = r.lower()
                if low in caps and (not accounting_complete or live_capped_cum[low] >= caps[low]):
                    print(f"  SKIP PR #{num}: @{r} is at cap ({live_capped_cum[low]}/{caps[low]}).")
                    cap_blocked = True
                    break
            if cap_blocked:
                skipped += 1
                continue

            # 3. Replacement safety: ADD and verify new reviewer(s) BEFORE removing old reviewer(s)
            #    so a failed POST never leaves the PR unassigned.
            if to_add:
                resp = gh_api(
                    f"repos/{repo}/pulls/{num}/requested_reviewers",
                    method="POST",
                    payload={"reviewers": to_add},
                )
                got = {
                    str((u or {}).get("login") or "").lower()
                    for u in ((resp or {}).get("requested_reviewers") or [])
                    if isinstance(u, dict)
                }
                for r in to_add:
                    if r.lower() not in got:
                        raise RuntimeError(f"GitHub did not add @{r} to requested_reviewers")
                    if r.lower() in caps:
                        live_capped_cum[r.lower()] += 1

            if to_remove:
                gh_api(
                    f"repos/{repo}/pulls/{num}/requested_reviewers",
                    method="DELETE",
                    payload={"reviewers": to_remove},
                )
                for r in to_remove:
                    if r.lower() in caps and live_capped_cum[r.lower()] > 0:
                        live_capped_cum[r.lower()] -= 1

            # 4. Always reconcile intentional empty-reviewer holds (DELETE-only) because
            #    GitHub does not trigger PR Event Bridge on review_request_removed.
            if sync_cards or (to_remove and not to_add):
                subprocess.run(
                    [sys.executable, str(sync_script), "--repo", repo, "--pr", str(num), "--event", "reconcile"],
                    check=True,
                )
            succeeded += 1
        except Exception as exc:
            failed += 1
            print(f"::warning::Failed migrating PR #{num}: {exc}", file=sys.stderr)

    return succeeded, skipped, failed


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", default="vision-last-exam/vision-last-exam")
    ap.add_argument("--apply", action="store_true", help="Actually execute GitHub reviewer mutations")
    ap.add_argument("--sync-cards", action="store_true", help="Also reconcile sticky overview cards on every mutated PR")
    ap.add_argument("--skip-stage2", action="store_true", help="Leave 1/2 approved PRs completely untouched")
    ap.add_argument("--limit", type=int, default=0, help="Optional cap on number of PRs to mutate (for phased batches)")
    ap.add_argument("--output-json", default="", help="Optional path to save the full migration plan JSON")
    args = ap.parse_args()

    cfg = load_config()
    domains: dict[str, list[str]] = {
        k: [str(u).strip() for u in (v or []) if str(u).strip()]
        for k, v in (cfg.get("domains") or {}).items()
    }
    caps: dict[str, int] = {
        str(k).strip().lower(): int(v)
        for k, v in (cfg.get("max_workload") or {}).items()
        if str(k).strip() and not isinstance(v, bool)
    }

    prs, open_complete = fetch_open_prs(args.repo)
    closed_counts, closed_complete = fetch_closed_decisive_counts(args.repo, set(caps.keys())) if caps else (Counter(), True)

    plan, locked_counts, locked_pending, added_stage1, added_stage2, sim_pending = plan_migration(
        prs,
        cfg=cfg,
        closed_counts=closed_counts,
        closed_complete=closed_complete,
        open_complete=open_complete,
        skip_stage2=args.skip_stage2,
    )
    if args.limit and args.limit > 0:
        plan = plan[: args.limit]

    print(f"=== VLE Domain Reviewer Migration ({'APPLY' if args.apply else 'DRY-RUN'}) ===")
    print(f"Accounting complete: open={open_complete}, closed={closed_complete}")
    print(f"Locked counts: {dict(locked_counts)}")
    print(f"Planned actual mutations: {len(plan)} (no-ops already matching target domain reviewer are skipped)")
    print()

    all_reviewers = sorted(
        {u for pool in domains.values() for u in pool},
        key=lambda u: (-sim_pending[u.lower()], u.lower()),
    )
    print(f"{'Reviewer':20s} | {'Locked':>6s} | {'New 1st':>7s} | {'New 2nd':>7s} | {'Total Pending':>13s} | {'Cap':>5s}")
    print("-" * 74)
    for u in all_reviewers:
        low = u.lower()
        cap_s = str(caps[low]) if low in caps else "-"
        print(
            f"{u:20s} | {locked_pending[low]:6d} | {added_stage1[low]:7d} | {added_stage2[low]:7d} | {sim_pending[low]:13d} | {cap_s:>5s}"
        )

    print("\n--- Stage-2 Retargets (1/2 approved, unengaged out-of-domain 2nd reviewer) ---")
    for p in [x for x in plan if x["stage"] == "stage2_retarget"]:
        print(f"  #{p['number']:3d} [{p['domain']:9s}] 1st={p['approvers']} | {p['old_reviewers']} -> {p['new_reviewers']}")

    print(f"\n--- Stage-1 Untouched Reassignments ({sum(1 for x in plan if x['stage']=='stage1_untouched')} PRs) ---")
    for p in [x for x in plan if x["stage"] == "stage1_untouched"]:
        print(f"  #{p['number']:3d} [{p['domain']:9s}] {p['old_reviewers']} -> {p['new_reviewers']}")

    if args.output_json:
        Path(args.output_json).write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\nSaved migration plan to {args.output_json}")

    if not args.apply:
        print("\nDry-run complete. Re-run with --apply to execute these mutations.")
        return 0

    # Compute exact current cumulative count for capped reviewers right before apply.
    initial_capped = Counter(closed_counts)
    for pr in prs:
        if pr.get("isDraft"):
            continue
        lbls = {str(l.get("name") or "") for l in ((pr.get("labels") or {}).get("nodes") or [])}
        if "infra" in lbls or "design-todo" in lbls:
            continue
        author_low = str(((pr.get("author") or {}).get("login")) or "").lower()
        engaged: set[str] = set()
        for rr in ((pr.get("reviewRequests") or {}).get("nodes") or []):
            u = str(((rr or {}).get("requestedReviewer") or {}).get("login") or "").lower()
            if u in caps and u != author_low:
                engaged.add(u)
        for rv in ((pr.get("reviews") or {}).get("nodes") or []):
            u = str(((rv or {}).get("author") or {}).get("login") or "").lower()
            if u in caps and u != author_low and rv.get("state") in {"APPROVED", "CHANGES_REQUESTED"}:
                engaged.add(u)
        for u in engaged:
            initial_capped[u] += 1

    ok, skipped, failed = apply_plan(
        args.repo,
        plan,
        cfg=cfg,
        initial_capped_cum=initial_capped,
        accounting_complete=(open_complete and closed_complete),
        closed_capped_counts=closed_counts,
        skip_stage2=args.skip_stage2,
        sync_cards=args.sync_cards,
    )
    print(f"\nMigration finished: succeeded={ok}, skipped={skipped}, failed={failed}.")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
