#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"

test -r metabase.env
test -s rds-us-east-1-bundle.pem
docker run --detach \
  --name metabase \
  --restart unless-stopped \
  --publish 127.0.0.1:3000:3000 \
  --env-file metabase.env \
  --volume "$PWD/rds-us-east-1-bundle.pem:/etc/metabase/rds-us-east-1-bundle.pem:ro" \
  --log-opt max-size=10m --log-opt max-file=3 \
  metabase/metabase:v0.65.8
