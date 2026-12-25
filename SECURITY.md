# Security

## Head-unit certificate and private key

The plugin needs a head-unit certificate pair (`AAHU.CRT` and `AAHU.KEY`, PEM) issued for
Android Auto. The build reads matching `*.crt` and `*.key` files from `certs/` and copies
them into the USB payload and the release zip.

- The pair used by this project is tracked in `certs/`. It is the shared head-unit certificate
  that the upstream project publishes, so treat it as public, not as a confidential secret.
  Release zips built from this repository contain it.
- Do not add a personal or otherwise confidential certificate pair to `certs/`. Use your own
  `AAHU.CRT`/`AAHU.KEY` on the stick root instead; those names are git-ignored.
- If a confidential key is ever committed by mistake, removing the file is not enough: rewrite
  the history (`git filter-repo`) and force-push, then rotate the key.
- Do not attach confidential certificates, private keys or full CIC flash dumps to public
  issues. Logs can contain identifiers; review them before uploading.

## Reporting a vulnerability

Report suspected security problems privately through GitHub's private vulnerability
reporting/security advisory for this repository. Include the affected version, steps to
reproduce and any relevant logs. Do not open a public issue with secrets or exploit details.

## Scope

The installer modifies CIC files in flash and the HMI plugin runs with the CIC's own
privileges. Changes to installer scripts, flash write paths, the boot/restore flow and the
certificate handling deserve extra review. See [CONTRIBUTING.md](CONTRIBUTING.md).
