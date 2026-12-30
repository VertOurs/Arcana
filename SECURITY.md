# Security

## Report a problem

Please do not describe a security problem in a public issue. Use "Report a vulnerability" in the [Security tab](https://github.com/VertOurs/Arcana/security) of the repository. If that button is missing, open an issue that only asks for a private contact, without any detail.

This is a small project run by volunteers: expect an answer within a few days, not hours.

## Supported versions

Nothing is released yet. Only the current state of `main` gets fixes.

## What Arcana does with privileges

- Arcana never runs as root, and refuses to start as root.
- It asks for no password. The tools it opens ask for the administrator password themselves.
- It opens no network connection. Two lines of its menu open a page of GitHub in your browser, when you choose them.
