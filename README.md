# Python Backend

Three common backend problems, with tests. Built with AI assistance (Claude).

| File | Problem | Approach |
|---|---|---|
| `rate_limiter.py` | 5 requests per 60 s per user | Deque per user; each timestamp is added and removed once, so O(1) amortised. A request exactly 60 s old has expired. |
| `payments.py` | Never charge twice on retry | Unique idempotency key inserted before charging; stored response replayed. |
| `n_plus_one.py` | 51 queries to list 50 orders | N+1: one query for the list plus one per row. A JOIN does it in 1. |

**Two identical payments at once:** only one INSERT succeeds and charges. The other
gets 409 while processing, or the saved response afterwards. A changed body gets 422.

**Limits:** the rate limiter is in memory (one process; idle users are not evicted;
use Redis to scale out). The payment gateway is a stub.

## Run
    pip install -r requirements.txt
    pytest
    uvicorn payments:app --reload
