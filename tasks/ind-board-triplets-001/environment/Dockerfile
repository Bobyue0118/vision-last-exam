FROM python:3.11-slim

RUN pip install --no-cache-dir numpy==1.26.4 scipy==1.15.3 opencv-python-headless==4.11.0.86 pillow==11.3.0
WORKDIR /workspace
COPY assets/ /workspace/
CMD ["sleep", "infinity"]
