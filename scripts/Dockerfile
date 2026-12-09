FROM kalilinux/kali-rolling:latest
RUN apt-get update && \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    python3 openssl tcpdump iproute2 iputils-ping curl ca-certificates && \
    rm -rf /var/lib/apt/lists/*
RUN mkdir -p /etc/network /lab
WORKDIR /lab
VOLUME ["/etc/network", "/lab"]
CMD ["/bin/bash", "-i"]
