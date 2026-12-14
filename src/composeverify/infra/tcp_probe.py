"""Implementación de TcpProbe para verificar conectividad TCP."""

from __future__ import annotations

import socket


class TcpProbeImpl:
    """Sonda TCP que verifica conectividad con timeout."""

    def can_connect(self, host: str, port: int, timeout_s: float = 3.0) -> bool:
        """Verifica si se puede conectar a host:port por TCP.

        Args:
            host: Host o IP.
            port: Puerto.
            timeout_s: Timeout en segundos.

        Returns:
            True si la conexión TCP se establece dentro del timeout.
        """
        try:
            with socket.create_connection((host, port), timeout=timeout_s):
                return True
        except (OSError, socket.timeout, ConnectionRefusedError):
            return False
