"""Model architectures: Baseline LFCC+GMM, AASIST, and SSL-AASIST."""

from src.models.ssl_aasist import SSLAASIST, load_sslaasist_checkpoint

__all__ = [
    "extract_lfcc",
    "LFCCGMMBaseline",
    "SSLAASIST",
    "load_sslaasist_checkpoint",
]


def __getattr__(name: str):
    if name in ("extract_lfcc", "LFCCGMMBaseline"):
        from src.models import baseline_gmm
        return getattr(baseline_gmm, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
