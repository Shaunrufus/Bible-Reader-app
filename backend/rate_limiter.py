# Add to your bible_loader.py or create rate_limiter.py
import time
from collections import defaultdict

class RateLimiter:
    def __init__(self):
        self.last_request = defaultdict(float)
        self.min_delay = {"ESV": 3, "NIV": 3, "KJV": 0}  # Seconds between requests
    
    def can_request(self, version):
        now = time.time()
        if now - self.last_request[version] >= self.min_delay[version]:
            self.last_request[version] = now
            return True
        return False

rate_limiter = RateLimiter()
