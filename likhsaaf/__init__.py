"""LikhSaaf — AI ko humari wali typing samjhao.

Zero-dependency guard between Roman Urdu/Hinglish users and LLMs:
normalize messy spelling, shield negations/constraints, detect script
and code-mixing, estimate token cost per script, and wrap the message
so the model replies in the script the user actually used.
"""
from .detect import detect
from .normalize import normalize
from .shield import shield
from .tokens import estimate
from .wrap import analyze, wrap

__version__ = "0.1.1"
__all__ = ["detect", "normalize", "shield", "estimate", "analyze", "wrap",
           "__version__"]
