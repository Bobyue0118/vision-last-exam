"""Offline regression tests for migrate_domain_reviewers.py safety guarantees."""
from __future__ import annotations

import unittest
from collections import Counter
from unittest import mock

import migrate_domain_reviewers as mig


CFG = {
    "merge_maintainers": ["YihDu", "tongxuluo", "bijiaxihh", "WangRongsheng"],
    "max_workload": {"haideraltahan": 2},
    "categories": {"task-fix": ["bijiaxihh"], "new-task": ["lijm48", "joeyyhu", "hxwxss", "haideraltahan"]},
    "domains": {
        "phys": ["lijm48", "tongxuluo"],
        "med": ["WangRongsheng"],
        "bio": ["hxwxss", "haideraltahan"],
        "art": ["rosierao", "tongxuluo"],
    },
}


def make_pr(
    number: int,
    *,
    domain: str = "phys",
    labels: tuple[str, ...] = ("new-task", "waiting-on-reviewer"),
    author: str = "contrib",
    reqs: tuple[str, ...] = ("joeyyhu",),
    reviews: list[dict] | None = None,
    comments: list[dict] | None = None,
    threads: list[dict] | None = None,
    draft: bool = False,
    state: str = "OPEN",
    head: str = "aaa111",
    truncated_key: str | None = None,
) -> dict:
    def pi(key: str) -> dict:
        return {"hasNextPage": key == truncated_key}

    return {
        "number": number,
        "state": state,
        "title": f"[Task] {domain}-demo-{number:03d}",
        "isDraft": draft,
        "headRefOid": head,
        "author": {"login": author},
        "labels": {"pageInfo": pi("labels"), "nodes": [{"name": l} for l in labels]},
        "files": {"nodes": [{"path": f"tasks/{domain}-demo-{number:03d}/task.toml"}]},
        "reviewRequests": {"pageInfo": pi("reviewRequests"), "nodes": [{"requestedReviewer": {"login": u}} for u in reqs]},
        "reviews": {"pageInfo": pi("reviews"), "nodes": reviews or []},
        "comments": {"pageInfo": pi("comments"), "nodes": comments or []},
        "reviewThreads": {"pageInfo": pi("reviewThreads"), "nodes": threads or []},
    }


class MigrateSafetyTests(unittest.TestCase):
    def test_protected_labels_2of2_ineligible_approvers_discussions_and_truncation_are_locked(self):
        prs = [
            # Conflicting protected label alongside waiting-on-reviewer -> LOCKED
            make_pr(1, labels=("new-task", "waiting-on-reviewer", "waiting-on-author")),
            make_pr(2, labels=("new-task", "waiting-on-reviewer", "v0.2-candidate")),
            make_pr(3, labels=("new-task", "waiting-on-reviewer", "ready-to-merge")),
            # Missing new-task label -> LOCKED
            make_pr(4, labels=("waiting-on-reviewer",)),
            # Already 2/2 approved -> LOCKED
            make_pr(
                5,
                reviews=[
                    {"author": {"login": "WangRongsheng", "__typename": "User"}, "authorAssociation": "COLLABORATOR", "state": "APPROVED", "commit": {"oid": "aaa111"}},
                    {"author": {"login": "lijm48", "__typename": "User"}, "authorAssociation": "COLLABORATOR", "state": "APPROVED", "commit": {"oid": "aaa111"}},
                ],
            ),
            # 1/2 approved with a third-party human comment -> LOCKED
            make_pr(
                6,
                reviews=[{"author": {"login": "WangRongsheng", "__typename": "User"}, "authorAssociation": "COLLABORATOR", "state": "APPROVED", "commit": {"oid": "aaa111"}}],
                comments=[{"author": {"login": "Qiming-Zhu", "__typename": "User"}}],
            ),
            # 1/2 approval from unaffiliated outsider -> NOT eligible approval, treated as in-discussion LOCKED
            make_pr(
                7,
                reviews=[{"author": {"login": "outsider", "__typename": "User"}, "authorAssociation": "NONE", "state": "APPROVED", "commit": {"oid": "aaa111"}}],
            ),
            # Truncated review history -> fail-closed LOCKED
            make_pr(8, truncated_key="reviews"),
            # Review thread comment from human -> LOCKED
            make_pr(
                9,
                threads=[{"comments": {"pageInfo": {"hasNextPage": False}, "nodes": [{"author": {"login": "rosierao", "__typename": "User"}}]}}],
            ),
            # Valid stage1 untouched -> TARGET
            make_pr(10, domain="phys", reqs=("joeyyhu",)),
            # Valid stage2 retarget (strictly 1 eligible approval, zero third-party discussion, out-of-domain unengaged req) -> TARGET
            make_pr(
                11,
                domain="phys",
                reqs=("joeyyhu",),
                reviews=[{"author": {"login": "WangRongsheng", "__typename": "User"}, "authorAssociation": "COLLABORATOR", "state": "APPROVED", "commit": {"oid": "aaa111"}}],
            ),
        ]

        plan, locked_counts, *_ = mig.plan_migration(
            prs, cfg=CFG, closed_counts=Counter(), closed_complete=True, open_complete=True
        )
        planned_nums = [p["number"] for p in plan]
        self.assertEqual(planned_nums, [11, 10])
        self.assertEqual(locked_counts["protected_label"], 3)
        self.assertEqual(locked_counts["other_queue_state"], 1)
        self.assertEqual(locked_counts["already_2_of_2"], 1)
        self.assertEqual(locked_counts["stage2_locked"], 1)
        self.assertEqual(locked_counts["stage1_in_discussion"], 2)
        self.assertEqual(locked_counts["truncated_history"], 1)

    def test_capped_reviewer_fails_closed_when_closed_accounting_incomplete(self):
        prs = [
            make_pr(20, domain="bio", reqs=("joeyyhu",)),
            # B2 regression: bio PR authored by hxwxss with haideraltahan already assigned must NOT be stripped to []
            make_pr(21, domain="bio", author="hxwxss", reqs=("haideraltahan",)),
            # B1 regression: unattributed (deleted/ghost) comment must lock the PR
            make_pr(22, domain="phys", reqs=("joeyyhu",), comments=[{"author": None}]),
        ]
        plan, locked_counts, *_ = mig.plan_migration(
            prs, cfg=CFG, closed_counts=Counter(), closed_complete=False, open_complete=True
        )
        self.assertEqual([p["number"] for p in plan], [20])
        self.assertEqual(plan[0]["new_reviewers"], ["hxwxss"])
        self.assertEqual(locked_counts["unknown_participant"], 1)

    def test_apply_revalidates_live_state_adds_before_removing_and_releases_capped_first(self):
        # PR #30 releases haideraltahan (art -> rosierao); PR #31 adds haideraltahan (bio -> haideraltahan).
        # Even when haideraltahan starts at cap=2, #30 runs first and frees a slot for #31!
        pr30 = make_pr(30, domain="art", reqs=("haideraltahan",))
        pr31 = make_pr(31, domain="bio", reqs=("joeyyhu",))
        # PR #32 drifts (head changes) before apply -> must be skipped!
        pr32_plan = make_pr(32, domain="phys", reqs=("joeyyhu",), head="aaa111")
        pr32_live = make_pr(32, domain="phys", reqs=("joeyyhu",), head="bbb222")

        plan = [
            {
                "number": 31, "title": pr31["title"], "domain": "bio", "stage": "stage1_untouched",
                "head": "aaa111", "labels": ["new-task", "waiting-on-reviewer"], "author": "contrib",
                "approvers": [], "old_reviewers": ["joeyyhu"], "new_reviewers": ["haideraltahan"],
            },
            {
                "number": 30, "title": pr30["title"], "domain": "art", "stage": "stage1_untouched",
                "head": "aaa111", "labels": ["new-task", "waiting-on-reviewer"], "author": "contrib",
                "approvers": [], "old_reviewers": ["haideraltahan"], "new_reviewers": ["rosierao"],
            },
            {
                "number": 32, "title": pr32_plan["title"], "domain": "phys", "stage": "stage1_untouched",
                "head": "aaa111", "labels": ["new-task", "waiting-on-reviewer"], "author": "contrib",
                "approvers": [], "old_reviewers": ["joeyyhu"], "new_reviewers": ["lijm48"],
            },
        ]

        live_map = {30: pr30, 31: pr31, 32: pr32_live}
        calls: list[tuple[str, str, dict | None]] = []

        def fake_api(endpoint, *, method="GET", payload=None):
            calls.append((method, endpoint, payload))
            if method == "POST":
                revs = (payload or {}).get("reviewers") or []
                return {"requested_reviewers": [{"login": r} for r in revs]}
            return {}

        with mock.patch.object(mig, "fetch_single_pr", side_effect=lambda repo, n: live_map[n]), \
             mock.patch.object(mig, "gh_api", side_effect=fake_api):
            ok, skipped, failed = mig.apply_plan(
                "example/vle",
                plan,
                cfg=CFG,
                initial_capped_cum=Counter({"haideraltahan": 2}),
                accounting_complete=True,
            )

        self.assertEqual((ok, skipped, failed), (2, 1, 0))
        # PR #30 executed BEFORE PR #31, and for each PR POST happened BEFORE DELETE!
        self.assertEqual(
            calls,
            [
                ("POST", "repos/example/vle/pulls/30/requested_reviewers", {"reviewers": ["rosierao"]}),
                ("DELETE", "repos/example/vle/pulls/30/requested_reviewers", {"reviewers": ["haideraltahan"]}),
                ("POST", "repos/example/vle/pulls/31/requested_reviewers", {"reviewers": ["haideraltahan"]}),
                ("DELETE", "repos/example/vle/pulls/31/requested_reviewers", {"reviewers": ["joeyyhu"]}),
            ],
        )

    def test_post_failure_never_deletes_old_reviewer(self):
        pr40 = make_pr(40, domain="phys", reqs=("joeyyhu",))
        plan = [{
            "number": 40, "title": pr40["title"], "domain": "phys", "stage": "stage1_untouched",
            "head": "aaa111", "labels": ["new-task", "waiting-on-reviewer"], "author": "contrib",
            "approvers": [], "old_reviewers": ["joeyyhu"], "new_reviewers": ["lijm48"],
        }]
        methods_called: list[str] = []

        def fake_api(endpoint, *, method="GET", payload=None):
            methods_called.append(method)
            if method == "POST":
                return {"requested_reviewers": []}  # silent drop failure
            return {}

        with mock.patch.object(mig, "fetch_single_pr", return_value=pr40), \
             mock.patch.object(mig, "gh_api", side_effect=fake_api):
            ok, skipped, failed = mig.apply_plan(
                "example/vle", plan, cfg=CFG, initial_capped_cum=Counter(), accounting_complete=True
            )

        self.assertEqual((ok, skipped, failed), (0, 0, 1))
        self.assertEqual(methods_called, ["POST"])  # DELETE never called!


if __name__ == "__main__":
    unittest.main()
