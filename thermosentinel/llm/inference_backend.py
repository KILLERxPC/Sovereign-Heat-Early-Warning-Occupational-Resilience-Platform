"""
Pluggable CPU-First LLM Inference Backend.

Supports zero-GPU deterministic grounded templates (default), optional local
Ollama HTTP server, optional CPU llama.cpp (GGUF), and optional PyTorch/Transformers
(CUDA or CPU) without importing torch/transformers unless explicitly needed.
"""

from __future__ import annotations

import importlib.util
import logging
import os
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import requests

logger = logging.getLogger(__name__)


@dataclass
class BackendGenerationResult:
    """Result returned by an inference backend."""
    text: str
    raw_text: str
    model_id: str
    execution_mode: str  # "CUDA_TORCH", "CPU_TORCH", "CPU_LLAMA_CPP", "OLLAMA_LOCAL", "CPU_VERIFIED_TEMPLATE"
    device: str
    used_neural: bool


def _module_available(module_name: str) -> bool:
    """Checks module availability without importing heavy libraries."""
    try:
        return importlib.util.find_spec(module_name) is not None
    except Exception:
        return False


def detect_runtime_capabilities(check_ollama: bool = False) -> Dict[str, Any]:
    """
    Inspects available compute hardware and optional neural backends safely
    without forcing heavy GPU/PyTorch initialization in CPU-first mode.
    """
    configured_backend = os.getenv("THERMOSENTINEL_LLM_BACKEND", "auto").strip().lower()
    enable_local_hf = os.getenv("THERMOSENTINEL_ENABLE_LOCAL_HF", "").strip().lower() in ("1", "true", "yes")

    torch_installed = _module_available("torch")
    transformers_installed = _module_available("transformers")
    llama_cpp_installed = _module_available("llama_cpp")
    gguf_configured = bool(os.getenv("THERMOSENTINEL_GGUF_PATH", "").strip())

    # Only probe PyTorch/CUDA when local HF inference is explicitly requested or enabled,
    # keeping zero-GPU / CPU-template mode lightweight and free of heavy torch imports.
    should_probe_torch = (
        torch_installed
        and (
            configured_backend in ("transformers_cuda", "transformers_cpu")
            or (configured_backend == "auto" and enable_local_hf)
        )
    )

    cuda_available = False
    device_name = "cpu"
    gpu_name: Optional[str] = None
    if should_probe_torch:
        try:
            import torch  # noqa: WPS433

            cuda_available = bool(torch.cuda.is_available())
            if cuda_available:
                gpu_name = torch.cuda.get_device_name(0)
                device_name = f"cuda:0 ({gpu_name})"
        except Exception:
            cuda_available = False
            gpu_name = None

    ollama_url = os.getenv("OLLAMA_BASE_URL", "").strip()
    ollama_reachable = False
    if check_ollama and ollama_url:
        try:
            resp = requests.get(f"{ollama_url.rstrip('/')}/api/tags", timeout=0.6)
            ollama_reachable = resp.status_code == 200
        except Exception:
            ollama_reachable = False

    if configured_backend in ("template", "cpu_template", "deterministic"):
        active_mode = "CPU_VERIFIED_TEMPLATE"
        active_backend = "template"
    elif configured_backend == "ollama" or (configured_backend == "auto" and ollama_reachable):
        active_mode = "OLLAMA_LOCAL"
        active_backend = "ollama"
    elif configured_backend == "llama_cpp" or (
        configured_backend == "auto" and llama_cpp_installed and gguf_configured
    ):
        active_mode = "CPU_LLAMA_CPP"
        active_backend = "llama_cpp"
    elif cuda_available and transformers_installed and (
        configured_backend == "transformers_cuda" or (configured_backend == "auto" and enable_local_hf)
    ):
        active_mode = "CUDA_TORCH_READY"
        active_backend = "transformers_cuda"
    elif torch_installed and transformers_installed and (
        configured_backend == "transformers_cpu" or (configured_backend == "auto" and enable_local_hf)
    ):
        active_mode = "CPU_TORCH_READY"
        active_backend = "transformers_cpu"
    else:
        active_mode = "CPU_VERIFIED_TEMPLATE"
        active_backend = "template"

    device_label = device_name if active_backend in ("transformers_cuda", "transformers_cpu") else (
        "Ollama Local Runtime" if active_backend == "ollama" else (
            "CPU llama.cpp Runtime" if active_backend == "llama_cpp" else "CPU Deterministic Grounded Engine"
        )
    )

    return {
        "compute_device": device_name,
        "device_label": device_label,
        "cuda_available": cuda_available,
        "gpu_available": cuda_available and active_backend == "transformers_cuda",
        "gpu_name": gpu_name,
        "torch_installed": torch_installed,
        "transformers_installed": transformers_installed,
        "llama_cpp_installed": llama_cpp_installed,
        "ollama_configured": bool(ollama_url),
        "ollama_reachable": ollama_reachable,
        "configured_backend": configured_backend,
        "active_backend": active_backend,
        "llm_mode": active_mode,
        "gpu_required": False,
    }


def _strip_reasoning_tags(raw_text: str) -> str:
    """Strips optional reasoning tags and emojis from model output."""
    if "</ifm|think_faster>" in raw_text:
        cleaned = raw_text.split("</ifm|think_faster>")[-1]
    elif "</ifm|think>" in raw_text:
        cleaned = raw_text.split("</ifm|think>")[-1]
    else:
        cleaned = raw_text
    cleaned = cleaned.replace("<|ifm|im_end|>", "").strip()
    return "".join(ch for ch in cleaned if ord(ch) < 0x1F000).strip()


class LLMInferenceBackend:
    """
    Pluggable inference backend operating cleanly on CPU-only machines
    while supporting optional CUDA/CPU neural weights or Ollama/GGUF servers.
    """

    DEFAULT_HF_MODEL = "inception42/Jais-3-0.9B"
    DEFAULT_OLLAMA_MODEL = "qwen2.5:0.5b"

    def __init__(self, model_id: Optional[str] = None, backend: Optional[str] = None):
        self.backend = (backend or os.getenv("THERMOSENTINEL_LLM_BACKEND", "auto")).strip().lower()
        self.model_id = model_id or os.getenv("THERMOSENTINEL_LLM_MODEL", self.DEFAULT_HF_MODEL)
        self._hf_tokenizer: Any = None
        self._hf_model: Any = None
        self._hf_loaded = False
        self._hf_device = "cpu"
        self._llama_model: Any = None

    @property
    def is_neural_loaded(self) -> bool:
        return self._hf_loaded or self._llama_model is not None

    def try_load_transformers(self, allow_network: bool = False) -> bool:
        """Lazily loads optional HuggingFace weights only when explicitly enabled."""
        enable_hf = os.getenv("THERMOSENTINEL_ENABLE_LOCAL_HF", "").strip().lower() in ("1", "true", "yes")
        if self.backend in ("template", "cpu_template", "deterministic", "ollama", "llama_cpp"):
            return False
        if self.backend == "auto" and not enable_hf:
            return False
        if self._hf_loaded:
            return True
        if not (_module_available("torch") and _module_available("transformers")):
            return False

        # Configure scratch dirs lazily only when torch/triton might actually execute
        for env_key, path_val in (
            ("TRITON_CACHE_DIR", "/tmp/triton"),
            ("TORCH_EXTENSIONS_DIR", "/tmp/torch_extensions"),
        ):
            os.environ.setdefault(env_key, path_val)
            try:
                os.makedirs(path_val, exist_ok=True)
            except OSError:
                pass

        try:
            import torch
            from transformers import AutoModelForCausalLM, AutoTokenizer

            try:
                self._hf_tokenizer = AutoTokenizer.from_pretrained(
                    self.model_id,
                    local_files_only=True,
                    trust_remote_code=True,
                )
                local_only = True
            except Exception:
                if not allow_network:
                    self._hf_loaded = False
                    return False
                local_only = False
                self._hf_tokenizer = AutoTokenizer.from_pretrained(
                    self.model_id,
                    local_files_only=False,
                    trust_remote_code=True,
                )

            if self.backend != "transformers_cpu" and torch.cuda.is_available():
                try:
                    self._hf_device = "cuda:0"
                    self._hf_model = AutoModelForCausalLM.from_pretrained(
                        self.model_id,
                        dtype=torch.float16,
                        device_map="auto",
                        local_files_only=local_only,
                        trust_remote_code=True,
                    )
                    self._hf_loaded = True
                    return True
                except Exception as exc:
                    logger.warning("CUDA load failed (%s), falling back to CPU.", exc)

            # CPU execution path (no GPU required)
            self._hf_device = "cpu"
            self._hf_model = AutoModelForCausalLM.from_pretrained(
                self.model_id,
                dtype=torch.float32,
                device_map=None,
                low_cpu_mem_usage=True,
                local_files_only=local_only,
                trust_remote_code=True,
            )
            self._hf_loaded = True
            return True
        except Exception as exc:
            logger.info("Optional transformers weights unavailable (%s); using CPU template engine.", exc)
            self._hf_loaded = False
            return False

    def _try_ollama(self, messages: List[Dict[str, str]], max_tokens: int, temperature: float) -> Optional[BackendGenerationResult]:
        ollama_url = os.getenv("OLLAMA_BASE_URL", "").strip()
        if not ollama_url:
            return None
        model_name = os.getenv("THERMOSENTINEL_OLLAMA_MODEL", self.DEFAULT_OLLAMA_MODEL)
        try:
            resp = requests.post(
                f"{ollama_url.rstrip('/')}/api/chat",
                json={
                    "model": model_name,
                    "messages": messages,
                    "stream": False,
                    "options": {"num_predict": max_tokens, "temperature": temperature},
                },
                timeout=8.0,
            )
            if resp.status_code == 200:
                data = resp.json()
                raw = str(data.get("message", {}).get("content", "")).strip()
                if raw:
                    return BackendGenerationResult(
                        text=_strip_reasoning_tags(raw),
                        raw_text=raw,
                        model_id=model_name,
                        execution_mode="OLLAMA_LOCAL",
                        device="cpu/ollama",
                        used_neural=True,
                    )
        except Exception as exc:
            logger.debug("Ollama inference skipped: %s", exc)
        return None

    def _try_llama_cpp(self, messages: List[Dict[str, str]], max_tokens: int, temperature: float) -> Optional[BackendGenerationResult]:
        gguf_path = os.getenv("THERMOSENTINEL_GGUF_PATH", "").strip()
        if not gguf_path or not os.path.exists(gguf_path) or not _module_available("llama_cpp"):
            return None
        try:
            from llama_cpp import Llama

            if self._llama_model is None:
                n_threads = max(1, (os.cpu_count() or 2) - 1)
                self._llama_model = Llama(
                    model_path=gguf_path,
                    n_ctx=2048,
                    n_threads=n_threads,
                    n_gpu_layers=0,
                    verbose=False,
                )
            out = self._llama_model.create_chat_completion(
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
            )
            raw = out["choices"][0]["message"]["content"].strip()
            return BackendGenerationResult(
                text=_strip_reasoning_tags(raw),
                raw_text=raw,
                model_id=os.path.basename(gguf_path),
                execution_mode="CPU_LLAMA_CPP",
                device="cpu",
                used_neural=True,
            )
        except Exception as exc:
            logger.warning("llama.cpp CPU inference failed: %s", exc)
        return None

    def generate(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 160,
        temperature: float = 0.3,
        allow_network: bool = False,
    ) -> Optional[BackendGenerationResult]:
        """
        Attempts configured neural generation on CPU or GPU; returns None when
        running in deterministic zero-GPU template mode.
        """
        if self.backend in ("template", "cpu_template", "deterministic"):
            return None

        if self.backend in ("ollama", "auto"):
            res = self._try_ollama(messages, max_tokens=max_tokens, temperature=temperature)
            if res is not None:
                return res
            if self.backend == "ollama":
                return None

        if self.backend in ("llama_cpp", "auto"):
            res = self._try_llama_cpp(messages, max_tokens=max_tokens, temperature=temperature)
            if res is not None:
                return res
            if self.backend == "llama_cpp":
                return None

        if self.try_load_transformers(allow_network=allow_network) and self._hf_model is not None:
            try:
                import torch

                prompt = self._hf_tokenizer.apply_chat_template(
                    messages,
                    tokenize=False,
                    add_generation_prompt=True,
                    reasoning_effort="low",
                )
                if not prompt.endswith("</ifm|think_faster>\n"):
                    prompt = prompt + "</ifm|think_faster>\n"
                inputs = self._hf_tokenizer(prompt, return_tensors="pt").to(self._hf_model.device)
                with torch.no_grad():
                    outputs = self._hf_model.generate(
                        **inputs,
                        max_new_tokens=min(max_tokens, 256),
                        do_sample=temperature > 0.0,
                        temperature=max(temperature, 0.01) if temperature > 0.0 else None,
                        pad_token_id=self._hf_tokenizer.eos_token_id,
                    )
                gen_tokens = outputs[0][inputs["input_ids"].shape[-1]:]
                raw_text = self._hf_tokenizer.decode(gen_tokens, skip_special_tokens=False)
                mode = "CUDA_TORCH" if "cuda" in str(self._hf_model.device).lower() else "CPU_TORCH"
                return BackendGenerationResult(
                    text=_strip_reasoning_tags(raw_text),
                    raw_text=raw_text,
                    model_id=self.model_id,
                    execution_mode=mode,
                    device=str(self._hf_model.device),
                    used_neural=True,
                )
            except Exception as exc:
                logger.warning("Transformers generation failed (%s); using template fallback.", exc)

        return None
