"""Protection contre la force brute sur la connexion (phase 17).

Fenêtre glissante des ÉCHECS de connexion, en mémoire :
- par couple (adresse IP, email) : 5 échecs en 15 min → blocage de ce couple ;
- par adresse IP seule : 20 échecs en 15 min → blocage de l'IP (essais sur plusieurs comptes).
Une connexion réussie efface les échecs du couple. Le blocage renvoie HTTP 429 + Retry-After.

On ne bloque pas un email pour TOUTES les adresses IP : sinon un attaquant pourrait empêcher
la victime de se connecter (déni de service sur son compte).

Limite assumée : compteur en mémoire d'UN processus (remis à zéro au redémarrage, non partagé
entre plusieurs workers). Suffisant pour le déploiement du PFE (un seul processus backend) ;
en production à plusieurs instances, il faudrait un stockage partagé (Redis).
"""

import threading
import time
from collections import deque


class LoginThrottle:
    def __init__(self, max_per_account: int = 5, max_per_ip: int = 20, window_s: float = 15 * 60,
                 clock=time.monotonic) -> None:
        self.max_per_account, self.max_per_ip, self.window_s = max_per_account, max_per_ip, window_s
        self._clock = clock
        self._failures: dict[tuple, deque] = {}
        self._lock = threading.Lock()

    def _recent(self, key: tuple) -> deque:
        q = self._failures.setdefault(key, deque())
        limit = self._clock() - self.window_s
        while q and q[0] <= limit:
            q.popleft()
        return q

    def retry_after(self, ip: str, email: str) -> int:
        """0 si la tentative est autorisée, sinon le nombre de secondes à attendre."""
        with self._lock:
            waits = []
            for key, maximum in (((ip, email.lower()), self.max_per_account), ((ip,), self.max_per_ip)):
                q = self._recent(key)
                if len(q) >= maximum:
                    waits.append(q[0] + self.window_s - self._clock())
            return max(1, int(max(waits)) + 1) if waits else 0

    def record_failure(self, ip: str, email: str) -> None:
        with self._lock:
            now = self._clock()
            self._recent((ip, email.lower())).append(now)
            self._recent((ip,)).append(now)

    def record_success(self, ip: str, email: str) -> None:
        with self._lock:
            self._failures.pop((ip, email.lower()), None)

    def reset(self) -> None:
        with self._lock:
            self._failures.clear()


login_throttle = LoginThrottle()
