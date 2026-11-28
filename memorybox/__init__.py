"""Memory in a Box -- a token-saving memory system for AI agents.

Five layers: a context packer (working memory), an episodic log, a
semantic fact store, a procedural skills registry, and a forgetting
engine. Local only, no network, no LLM dependency.

Drop-in surface for host applications:

    from memorybox import MemoryBox
"""

from .api import MemoryBox
from .packer import PackResult

__version__ = "0.1.0"
__all__ = ["MemoryBox", "PackResult", "__version__"]
