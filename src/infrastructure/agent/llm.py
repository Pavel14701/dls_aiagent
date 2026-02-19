from llama_index.llms.ollama import Ollama

from config import LLMConfig


def build_llm(config: LLMConfig) -> Ollama:
    return Ollama(
        model=config.model_id,
        base_url=config.host,  # http://localhost:11434
        temperature=config.temperature,
        request_timeout=120,
    )