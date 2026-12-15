# Web dashboard — optional extension

Copy the contents of this package into the root of the existing repository. No existing source files are overwritten. The dashboard calls the original sequential and MPI programs and parses their JSON output. It does not fake timings or results.

## Local Windows / Docker Desktop

Run from the project root:

```powershell
docker compose build node1
docker compose -f compose.yaml -f compose.dashboard.yaml build node1
docker compose -f compose.yaml -f compose.dashboard.yaml up -d --no-build
docker compose -f compose.yaml -f compose.dashboard.yaml ps
docker compose -f compose.yaml -f compose.dashboard.yaml exec node1 python -m pytest -q
```

Open http://localhost:8501. Click Check four nodes, then Run serial + MPI. Check Oracle PASS and four distinct node names with four ranks. The dashboard inherits the base image (including its SSH key), while the other three nodes retain the original image. If the base image is rebuilt later, rebuild the dashboard too; all containers must share the matching SSH configuration. If needed recreate all four with `up -d --no-build --force-recreate` using the same compose files.

Logs: `docker compose -f compose.yaml -f compose.dashboard.yaml logs --tail 80 node1`.
Stop: `docker compose -f compose.yaml -f compose.dashboard.yaml stop`.
To return to the original CLI cluster: `docker compose -f compose.yaml -f compose.dashboard.yaml down` then `docker compose up -d --no-build`. No volumes are deleted by those commands.

## Optional cloud deployment

Use a Linux cloud VM with Docker Engine + Compose plugin installed, preferably 4+ vCPUs and 8 GB RAM for this demo (not a requirement). Cloud accounts may incur charges. Clone the repository after committing this extension, then run the same build and up commands in a shell on the VM. The dashboard port binds only to loopback, intentionally. Keep SSH and MPI ports private; do not expose the MPI SSH services to the internet. From your laptop use a tunnel:

```bash
ssh -L 8501:127.0.0.1:8501 USER@VM_PUBLIC_IP
```

Open http://localhost:8501 on your laptop while the tunnel is connected. If port 8501 is busy locally use `-L 8502:127.0.0.1:8501` and open localhost:8502. Run a real experiment, record the VM environment and node output and screenshot the results. For an externally accessible URL use an authenticated HTTPS reverse proxy configured by the VM administrator, not an unrestricted public simulation endpoint. Shut down/delete billable resources after the demo as appropriate.

A single cloud VM with four containers is a cloud-hosted local cluster, not a multi-machine cluster. Confirm whether that qualifies for the course bonus. No cloud deployment or Docker runtime validation was performed by the package author.
