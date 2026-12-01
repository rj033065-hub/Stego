# Public Release Checklist

## Version and Repository
- [x] API and CLI package metadata are currently aligned at 0.1.0; final public version remains unconfirmed.
- [ ] Confirm and add the intended `LICENSE` file; do not release under an assumed license.
- [ ] Initialize or review Git metadata before commit or publication.
- [ ] Review repository history and remove ignored or generated data where appropriate.
- [ ] Confirm no API keys, passwords, private carriers, or recovered payloads are present.

## Documentation
- [ ] README installation and commands reviewed.
- [ ] SECURITY.md reporting contact/process confirmed.
- [ ] CHANGELOG.md release version finalized.
- [ ] Architecture and CLI docs reviewed.

## Test Results
- [x] Backend/CLI pytest: 116 passed in the verified Windows environment.
- [x] Frontend lint passed.
- [x] Frontend production build passed.
- [x] Live Windows UI/API smoke tests passed.
- [x] CLI entry-point and package/wheel installation passed.
- [ ] Linux test matrix passed.
- [ ] Live external forensic tools tested; ExifTool, zsteg, and Steghide were unavailable.
- [ ] Live OpenRouter success and provider-failure tests completed; no API key was configured.

## Dependencies and Secrets
- [x] `pip check` reports no broken requirements.
- [x] Python `pip-audit` reports no known vulnerabilities after pip 26.3; the local CLI package is not listed by PyPI.
- [x] npm `npm audit` reports zero vulnerabilities.
- [ ] Existing key rotated/revoked after exposure; no key is currently configured.
- [ ] `.env` and `.env.local` files excluded; only examples remain for distribution.
- [ ] Production `DEBUG=false` and restricted CORS confirmed.

## Compatibility
- [ ] Windows installation and CLI entry-point verified.
- [ ] Linux installation and CLI entry-point verified.
- [ ] CLI-to-web and web-to-CLI packet compatibility tested.
- [ ] V1 compatibility and V2 packet format retained.

## Deployment
- [ ] Authentication and authorization added or deployment behind trusted authenticated gateway.
- [ ] Redis/shared or proxy rate limiting selected for multi-worker deployment.
- [ ] Reverse proxy, TLS, request limits, and security headers confirmed.
- [ ] External-tool binaries and timeouts configured explicitly.
