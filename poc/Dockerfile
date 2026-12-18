FROM nvcr.io/nvidia/base/ubuntu:24.04
USER root
RUN apt-get update && apt-get install -y --no-install-recommends python3.12 curl ca-certificates && rm -rf /var/lib/apt/lists/* \
 && ln -sf /usr/bin/python3.12 /usr/local/bin/python3 && ls -l /usr/bin/python3.12
USER ubuntu
