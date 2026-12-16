"""Settings written for Strata, the project Quasar was forked from: STRATA_X counts as QUASAR_X where QUASAR_X is not set."""
import os

OLD, NEW = "STRATA_", "QUASAR_"
#: names of places and downloads: they describe the Strata installation, which may stand beside this one
PLACES = ("_DIR", "_FILE", "_HOME", "_ROOT", "_REPO", "_FEED", "_URL")


def with_new_names(env: dict) -> dict:
    """`env` with every STRATA_X under its present name; a QUASAR_X given beside it wins."""
    out = {k: v for k, v in env.items() if not str(k).startswith(OLD)}
    for k, v in env.items():
        if str(k).startswith(OLD):
            out.setdefault(NEW + str(k)[len(OLD):], v)
    return out


def adopt_environment() -> None:
    for k in [k for k in os.environ if k.startswith(OLD) and not k.endswith(PLACES)]:
        os.environ.setdefault(NEW + k[len(OLD):], os.environ[k])
