"""Shared furniture: the site header and footer live once in
tools/partials/ (SPEC SS10); every generator stamps from there."""
import os
import re

_PARTIALS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "partials")


def _partial(name):
    """Shared furniture (SPEC SS10): the header and footer live once in
    tools/partials/; every generator stamps from there."""
    with open(os.path.join(_PARTIALS, name), encoding="utf-8") as fh:
        return fh.read()


def _prefixed_partial(name):
    """The partial with its relative links stepped up one directory —
    photo pages live in photo/. Absolute URLs are never prefixed."""
    block = _partial(name)
    block = re.sub(r'href="(?!https?:)', 'href="../', block)
    block = re.sub(r'src="(?!https?:)', 'src="../', block)
    return block
