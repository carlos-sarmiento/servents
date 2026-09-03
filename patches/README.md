# Patched dependency wheels

Wheels republished here to keep ServEnts installable while upstream
dependency fixes are pending.

## pyserde-0.32.1-py3-none-any.whl

**Byte-identical to the official PyPI pyserde==0.32.1 wheel, except one line
of METADATA:**

```text
- Requires-Dist: typing-extensions<4.16.0,>=4.1.0
+ Requires-Dist: typing-extensions<4.17.0,>=4.1.0
```

### Why this exists

Home Assistant 2026.9.0 hard-pins typing-extensions>=4.16.0,<5.0, while every
released pyserde (0.28.0 through 0.32.1) caps typing-extensions<4.16.0. The
pip resolver therefore cannot install pyserde into an HA 2026.9.0 environment:

> Because pyserde>=0.31.6 depends on typing-extensions>=4.1.0,<4.16.0 and
> typing-extensions>=4.16.0,<5.0, we can conclude that pyserde>=0.31.6
> cannot be used.

This breaks the ServEnts integration setup, which cascades into domovoy app
failures (Service servents.create_entity not found).

The upstream fix is pyserde PR #788 (yukinarit/pyserde), which relaxes the pin
the same way this wheel does. Until it is released, the ServEnts manifest
references this wheel via a PEP 508 direct URL:

```text
"pyserde @ https://raw.githubusercontent.com/carlos-sarmiento/servents/master/patches/pyserde-0.32.1-py3-none-any.whl"
```

### Verification

- Rebuilt and re-hashed from the official PyPI wheel (no code changes).
- Installs cleanly alongside typing-extensions==4.16.0 (the HA 2026.9.0 pin).
- servents-data-model test suite: 54 passed; servents integration suite:
  301 passed — in a venv replicating the HA 2026.9.0 environment.
- sha256: a57610960459d4f51d4ac6ea4c2fe21938ef4fae328c6460d02469134e61e25c

### Removal

When pyserde releases the PR #788 fix, drop the direct-URL requirement from the
manifest and delete this directory.
