FROM python:3.10-slim
LABEL maintainer="Chris Partridge <chris@partridge.tech>"

# copy source files into Docker
COPY config.py /opt/
COPY daemon.py /opt/
COPY utilities.py /opt/
COPY requirements.txt /opt/

# install Python and pip
RUN pip3 install --no-cache -r /opt/requirements.txt

# set environment
WORKDIR /opt
ENTRYPOINT ["python3", "-u", "/opt/daemon.py", "-b", "https://ping.ohdear.app/93572120-6db9-4e3c-a547-10f821191f96"]