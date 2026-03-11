# core/circuit_breaker.py
# Circuit Breaker Pattern — Prevents cascading failures for external services
# States: CLOSED (normal) → OPEN (failing, reject calls) → HALF_OPEN (testing recovery)

import time
import threading
from core.logger import log
from core.reliability import structured_log

# ==========================================
# CIRCUIT BREAKER
# ==========================================

class CircuitBreaker:
    """
    Circuit breaker for external service calls (Ollama, Telegram, Web APIs).
    
    Prevents hammering a failing service by short-circuiting requests
    after a threshold of consecutive failures.
    
    States:
        CLOSED: Normal operation. Failures are counted.
        OPEN: Service considered down. All calls rejected immediately.
        HALF_OPEN: After cooldown, allow one test call to check recovery.
    
    Usage:
        ollama_breaker = CircuitBreaker("ollama", failure_threshold=5, recovery_timeout=60)
        
        if ollama_breaker.can_execute():
            try:
                result = call_ollama(...)
                ollama_breaker.record_success()
            except Exception as e:
                ollama_breaker.record_failure()
                raise
        else:
            # Service is down, use fallback
            ...
    """
    
    CLOSED = "CLOSED"
    OPEN = "OPEN"
    HALF_OPEN = "HALF_OPEN"

    def __init__(self, name, failure_threshold=5, recovery_timeout=60):
        """
        Args:
            name: Service name (e.g., 'ollama', 'telegram', 'web_api')
            failure_threshold: Number of consecutive failures before opening
            recovery_timeout: Seconds before trying again (OPEN → HALF_OPEN)
        """
        self.name = name
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        
        self._state = self.CLOSED
        self._failure_count = 0
        self._last_failure_time = 0
        self._success_count = 0
        self._lock = threading.Lock()

    @property
    def state(self):
        """Get current state, auto-transitioning from OPEN → HALF_OPEN if cooldown elapsed."""
        with self._lock:
            if self._state == self.OPEN:
                if time.time() - self._last_failure_time >= self.recovery_timeout:
                    self._state = self.HALF_OPEN
                    log(f"🔄 Circuit Breaker [{self.name}]: OPEN → HALF_OPEN (testing recovery)")
                    structured_log(
                        component=f"circuit_breaker_{self.name}",
                        operation="state_transition",
                        status="half_open",
                        extra={"from": "OPEN", "to": "HALF_OPEN"},
                    )
            return self._state

    def can_execute(self):
        """Check if a call should be allowed."""
        state = self.state  # Triggers auto-transition check
        
        if state == self.CLOSED:
            return True
        elif state == self.HALF_OPEN:
            return True  # Allow one test call
        else:  # OPEN
            return False

    def record_success(self):
        """Call this after a successful execution."""
        with self._lock:
            if self._state == self.HALF_OPEN:
                # Recovery successful — close the circuit
                log(f"✅ Circuit Breaker [{self.name}]: HALF_OPEN → CLOSED (recovered)")
                structured_log(
                    component=f"circuit_breaker_{self.name}",
                    operation="state_transition",
                    status="closed",
                    extra={"from": "HALF_OPEN", "to": "CLOSED"},
                )
            
            self._state = self.CLOSED
            self._failure_count = 0
            self._success_count += 1

    def record_failure(self):
        """Call this after a failed execution."""
        with self._lock:
            self._failure_count += 1
            self._last_failure_time = time.time()
            
            if self._state == self.HALF_OPEN:
                # Test call failed — reopen
                self._state = self.OPEN
                log(f"❌ Circuit Breaker [{self.name}]: HALF_OPEN → OPEN (recovery failed)")
                structured_log(
                    component=f"circuit_breaker_{self.name}",
                    operation="state_transition",
                    status="open",
                    extra={"from": "HALF_OPEN", "to": "OPEN", "reason": "recovery_failed"},
                )
            elif self._failure_count >= self.failure_threshold:
                self._state = self.OPEN
                log(f"🔴 Circuit Breaker [{self.name}]: CLOSED → OPEN (failures: {self._failure_count}/{self.failure_threshold})")
                structured_log(
                    component=f"circuit_breaker_{self.name}",
                    operation="state_transition",
                    status="open",
                    extra={
                        "from": "CLOSED", "to": "OPEN",
                        "failure_count": self._failure_count,
                        "threshold": self.failure_threshold,
                    },
                )

    def get_status(self):
        """Get current breaker status for monitoring."""
        return {
            "name": self.name,
            "state": self.state,
            "failure_count": self._failure_count,
            "failure_threshold": self.failure_threshold,
            "success_count": self._success_count,
            "recovery_timeout": self.recovery_timeout,
        }

    def force_reset(self):
        """Manually reset the circuit breaker (admin action)."""
        with self._lock:
            old_state = self._state
            self._state = self.CLOSED
            self._failure_count = 0
            log(f"🔧 Circuit Breaker [{self.name}]: Force reset from {old_state} → CLOSED")
            structured_log(
                component=f"circuit_breaker_{self.name}",
                operation="force_reset",
                status="closed",
                extra={"from": old_state},
            )


# ==========================================
# PRE-CONFIGURED BREAKERS
# ==========================================

ollama_breaker = CircuitBreaker("ollama", failure_threshold=5, recovery_timeout=60)
telegram_breaker = CircuitBreaker("telegram", failure_threshold=3, recovery_timeout=120)
web_api_breaker = CircuitBreaker("web_api", failure_threshold=5, recovery_timeout=90)


def get_all_breaker_status():
    """Get status of all circuit breakers for monitoring."""
    return {
        "ollama": ollama_breaker.get_status(),
        "telegram": telegram_breaker.get_status(),
        "web_api": web_api_breaker.get_status(),
    }
