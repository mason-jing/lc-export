FROM python:3.14-alpine

RUN apk add --no-cache \
      nss \
      ca-certificates

# Copy current directory to /usr/src/app
ADD . /usr/app
WORKDIR /usr/app

# Create out folder
RUN mkdir -p out

# Install lc-export
RUN python -m pip install .

ENTRYPOINT ["lc-export", "--folder", "out"]
