# Security

Prism Thief is a one-person static site (GitHub Pages) plus the pipeline
that builds it. If you find a security problem with either, please report
it privately so it can be fixed before it is discussed publicly.

## How to report

Use either of the contact routes the site itself publishes — there is no
email address in this file on purpose (see SECURITY-SPEC.md, workstream 3):

- The contact section of the site's Los Angeles page:
  https://neuralio444.github.io/prismthief.com/los-angeles.html#contact
- Instagram DM: https://www.instagram.com/prismthief

Please include what you found, where (URL or file), and how to reproduce
it. Screenshots or a short proof of concept help.

## What to expect

- An acknowledgment, usually within a week — this is a one-person
  operation, not a security team.
- A fix or a straight answer about why the report is not applicable.
- Credit for the find, if you want it, once the fix is live.

## Scope

In scope: this repository, the gallery pipeline (`tools/`), the GitHub
Actions workflows, and the served site at
https://neuralio444.github.io/prismthief.com/.

Out of scope: the Tumblr front door at prismthief.com (a different
platform — report platform issues to Tumblr), Substack and Instagram
(report to them directly), and anything that requires attacking a third
party to demonstrate.

The machine-readable version of this policy is at
`/.well-known/security.txt` on the site (RFC 9116).
