# EntryNav2 / ZGW: Diagnostic and Network Lab

**Research status:** [A crafted USB media cover produced root code execution and root SSH access in an isolated QEMU lab](FINDINGS.md). This result has not been demonstrated in the vehicle. The report sets out the observations and limitations for independent review.

This repository contains two separate Python tools for research on an owner-controlled BMW/MINI vehicle:

- `zgw_lab.py` is a **synthetic** TCP gateway on `127.0.0.1`. It does not run BMW firmware or establish how a real ZGW behaves.
- `hu_ssh.py` reads two fixed HU diagnostic identifiers over HSFZ or checks the SSH banner of an explicitly supplied endpoint. It does not enable a service, log in, change coding, or scan targets automatically.

Python 3 is sufficient; no additional packages are required.

## Tests

```sh
python3 -m unittest discover -s tests -v
```

The tests use synthetic responses and a local echo service. They do not require a vehicle.

## Synthetic gateway

```sh
python3 zgw_lab.py
python3 zgw_lab.py --allow-ssh --upstream-port 2222
```

The model listens only on IPv4 loopback, on port 12222 by default. In the first mode it closes connections; in the second it forwards them to an existing service on `127.0.0.1:2222`. It does not start an SSH server.

## Read-only HU diagnostics

First, inspect the planned requests without network access:

```sh
python3 hu_ssh.py inspect --gateway 192.0.2.10 --source 192.0.2.20 --dry-run
```

These addresses are from a reserved documentation range and must be replaced with the actual ENET configuration for a local measurement. `inspect` sends only ReadDataByIdentifier requests for `F101` and `172A` to HU address `0x63`. The `172A` IP layout is unverified for EntryEvo. JSON output may contain vehicle-specific information and should not be posted in public issues.

## Contributing

Contributions to protocol tests, documentation, and the synthetic model are welcome. Submit only your own data or data you have permission to share. Do not post firmware, credentials, or vehicle identifiers in issues or pull requests.

## Head-unit filesystem observed on the MINI

On 10 December 2026, after a signed Store update on a MINI F56 EntryEvo, the running head unit reported these ext4 mounts in `/proc/mounts`:

| Mount | Observed options | Consequence for a Store installation |
| --- | --- | --- |
| `/` (includes `/opt`) | `ro,relatime,data=ordered` | The system rejects writes to the plugin installation paths under `/opt` while this mount is read-only. |
| `/var/local` (includes `/var/local/data`) | `rw,nosuid,nodev,noexec,relatime,data=ordered` | The Store can save downloads and settings here. The kernel refuses direct execution of binaries from this mount. |

These flags describe the head unit on this vehicle. To reproduce the installation conditions in a head-unit emulator, model both mounts. The synthetic ZGW in this repository only forwards TCP traffic. The signed Android Auto installer and the read-only installation test live in the [EntryNav2 Store repository](https://github.com/elsi06/entrynav2_store/tree/v0.2.3-beta.1/hu_store).

## Separate emulator project

The [EntryEvo Shell Lab](https://github.com/elsi06/entryevo-shell-lab) contains a QEMU base-shell helper and separate offline ECU startup experiments built from locally supplied firmware copies. That repository does not contain the cover-art experiments. Those experiments **did reproduce root code execution repeatedly in a different isolated QEMU setup**: five of seven runs in one series, followed by root SSH access in two additional boots. See [FINDINGS.md](FINDINGS.md) for the evidence and limits.

Original code and text in this repository are available under the [MIT License](LICENSE).
