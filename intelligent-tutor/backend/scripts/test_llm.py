"""Vérifie que la clé NVIDIA et le LLM configurés fonctionnent.

Usage (depuis le dossier backend, venv activé) :
    python -m scripts.test_llm

Le module LLM complet (abstraction, prompts, sorties JSON validées) sera construit
en phase 8 ; ce script ne fait qu'un appel de contrôle.
"""

import sys
import time

import httpx

from app.core.config import get_settings


def main() -> int:
    s = get_settings()
    if s.nvidia_api_key is None or not s.nvidia_api_key.get_secret_value():
        print("ERREUR : NVIDIA_API_KEY est vide. Ajoute ta clé dans backend/.env")
        return 1

    print(f"Fournisseur : {s.llm_provider} | Modèle : {s.llm_model}")
    t0 = time.perf_counter()
    try:
        response = httpx.post(
            f"{s.nvidia_base_url}/chat/completions",
            headers={"Authorization": f"Bearer {s.nvidia_api_key.get_secret_value()}"},
            json={
                "model": s.llm_model,
                "messages": [
                    {"role": "system", "content": "Tu es un tuteur pédagogique. Réponds en français."},
                    {"role": "user", "content": "Explique en une phrase ce qu'est une liste en Python."},
                ],
                "max_tokens": 200,
                "temperature": 0.2,
                # Les modèles Nemotron 3.5 « réfléchissent » avant de répondre : on désactive
                # ce mode, sinon la réponse peut être vide (tokens consommés par le raisonnement).
                "chat_template_kwargs": {"enable_thinking": False},
            },
            timeout=60,
        )
    except httpx.HTTPError as exc:
        print(f"ERREUR réseau : {type(exc).__name__}: {exc}")
        return 1

    if response.status_code != 200:
        print(f"ERREUR HTTP {response.status_code} : {response.text[:300]}")
        return 1

    data = response.json()
    content = (data["choices"][0]["message"].get("content") or "").strip()
    if not content:
        print("ERREUR : réponse vide du modèle")
        return 1
    print(f"Réponse du LLM ({time.perf_counter() - t0:.1f} s) :")
    print(content)
    if usage := data.get("usage"):
        print(f"Tokens : {usage.get('prompt_tokens')} en entrée, {usage.get('completion_tokens')} en sortie")
    print("OK : le LLM NVIDIA fonctionne.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
