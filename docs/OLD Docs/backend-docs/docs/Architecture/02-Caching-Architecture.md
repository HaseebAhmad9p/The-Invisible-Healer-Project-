# Caching Architecture - A Beginner's Guide

## What is Caching?

**Caching** is like keeping a photocopy of something you use often, so you don't have to go to the original every time.

### Real-World Analogy

Imagine you're a student studying for exams:

- **Without cache:** Every time you need a formula, you go to the library, find the book, search for the page. Takes 10 minutes each time.
- **With cache:** You photocopy important formulas and keep them on your desk. Takes 5 seconds to look up.

The photocopy on your desk = **Cache**
The book in the library = **Database**

---

## Why Do We Need Caching?

### The Problem

In our health chatbot:

```
User asks: "What are symptoms of diabetes?"

Without Cache:
1. Query database for diabetes → 50ms
2. Query junction table for symptom IDs → 30ms
3. Query symptoms table → 40ms
4. Process and format → 20ms
Total: ~140ms per request

With 1 million users asking similar questions:
1,000,000 × 140ms = 140,000,000ms of database work
= 38.9 HOURS of processing time
```

The database would **crash** under this load!

### The Solution: Caching

```
User asks: "What are symptoms of diabetes?"

With Cache:
1. Check cache for "diabetes symptoms" → 1ms
2. Found! Return cached answer → 0ms
Total: ~1ms per request

With 1 million users:
1,000,000 × 1ms = 1,000,000ms
= 16.7 MINUTES of processing time
```

**140x faster!**

---

## Cache Hierarchy (L1, L2, L3)

We use multiple layers of cache, like having multiple places to store things:

```
┌─────────────────────────────────────────────────────────────┐
│                        USER REQUEST                          │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│  L1: IN-MEMORY CACHE (Python Dictionary)                    │
│  Speed: < 1ms | Size: Small | Location: Same process        │
│  Like: Notes on your desk                                   │
└─────────────────────────────────────────────────────────────┘
                              │ Miss?
                              ▼
┌─────────────────────────────────────────────────────────────┐
│  L2: REDIS CACHE (Separate Server)                          │
│  Speed: 1-5ms | Size: Medium | Location: Same network       │
│  Like: Filing cabinet in your office                        │
└─────────────────────────────────────────────────────────────┘
                              │ Miss?
                              ▼
┌─────────────────────────────────────────────────────────────┐
│  L3: DATABASE (PostgreSQL/Supabase)                         │
│  Speed: 50-200ms | Size: Large | Location: Could be remote  │
│  Like: Library across town                                  │
└─────────────────────────────────────────────────────────────┘
```

---

## L1: In-Memory Cache

### What Is It?

A Python dictionary that lives in your application's memory (RAM).

### Real-World Analogy

It's like **sticky notes on your monitor** - instantly accessible, but limited space.

### How It Works

```python
# Simple in-memory cache
MEMORY_CACHE = {}

def get_health_issue(name):
    # Step 1: Check memory cache first
    if name in MEMORY_CACHE:
        print("Found in memory! Super fast!")
        return MEMORY_CACHE[name]

    # Step 2: Not in memory, get from database
    result = database.query(f"SELECT * FROM health_issues WHERE name = '{name}'")

    # Step 3: Store in memory for next time
    MEMORY_CACHE[name] = result

    return result
```

### Characteristics

| Property | Value |
|----------|-------|
| Speed | < 1 millisecond |
| Size | Limited (uses your app's RAM) |
| Persistence | Lost when app restarts |
| Shared | No - each server instance has its own |

### When Data Disappears

- App restarts
- Server crashes
- Memory fills up (oldest items removed)

### Best For

- Most frequently accessed data
- Data that doesn't change often
- Small, quick lookups

---

## L2: Redis Cache

### What Is It?

**Redis** is a separate program that stores data in memory, but can be accessed by multiple applications.

### Real-World Analogy

It's like a **shared whiteboard** in the office - everyone can read/write to it, and it's pretty fast to access.

### How It Works

```python
import redis

# Connect to Redis server
redis_client = redis.Redis(host='localhost', port=6379)

def get_health_issue(name):
    # Step 1: Check memory cache
    if name in MEMORY_CACHE:
        return MEMORY_CACHE[name]

    # Step 2: Check Redis cache
    cached = redis_client.get(f"health:{name}")
    if cached:
        print("Found in Redis! Pretty fast!")
        result = json.loads(cached)
        MEMORY_CACHE[name] = result  # Also store in L1
        return result

    # Step 3: Get from database
    result = database.query(...)

    # Step 4: Store in both caches
    redis_client.set(f"health:{name}", json.dumps(result), ex=3600)  # expires in 1 hour
    MEMORY_CACHE[name] = result

    return result
```

### Characteristics

| Property | Value |
|----------|-------|
| Speed | 1-5 milliseconds |
| Size | Larger (dedicated memory) |
| Persistence | Can survive restarts (configurable) |
| Shared | Yes - all servers can access |

### Why Use Redis Over Just Memory?

```
Scenario: 3 servers handling requests

Without Redis:
┌──────────┐  ┌──────────┐  ┌──────────┐
│ Server 1 │  │ Server 2 │  │ Server 3 │
│ Cache: A │  │ Cache: B │  │ Cache: C │
└──────────┘  └──────────┘  └──────────┘
Each server has different cached data!
If user asks Server 2 for "A", it's a cache miss.

With Redis:
┌──────────┐  ┌──────────┐  ┌──────────┐
│ Server 1 │  │ Server 2 │  │ Server 3 │
└────┬─────┘  └────┬─────┘  └────┬─────┘
     │             │             │
     └─────────────┼─────────────┘
                   │
            ┌──────┴──────┐
            │   REDIS     │
            │ Cache: A,B,C│
            └─────────────┘
All servers share the same cache!
```

### Best For

- Data shared across multiple servers
- Larger datasets that don't fit in app memory
- Session data, user preferences
- Pre-computed results

---

## L3: Database

### What Is It?

The **source of truth** - where all your actual data lives permanently.

### Real-World Analogy

It's like the **official records room** - complete, authoritative, but takes time to access.

### Characteristics

| Property | Value |
|----------|-------|
| Speed | 50-200+ milliseconds |
| Size | Very large (disk storage) |
| Persistence | Permanent |
| Shared | Yes - single source of truth |

### Why It's Slower

```
Memory Access (L1/L2):
RAM → CPU
Speed of electricity through circuits
Nanoseconds

Database Access (L3):
Request → Network → Database Server → Disk → Process → Network → Response
Multiple hops, disk reads, network latency
Milliseconds to seconds
```

---

## The Full Cache Flow

Here's how a request flows through all layers:

```
User: "What helps with headaches?"

┌─────────────────────────────────────────────────────────────┐
│ STEP 1: Check L1 (Memory)                                   │
│ cache_key = "headache_remedies"                             │
│ if cache_key in MEMORY_CACHE:                               │
│     return MEMORY_CACHE[cache_key]  ← HIT! Return in <1ms   │
└─────────────────────────────────────────────────────────────┘
                              │ MISS
                              ▼
┌─────────────────────────────────────────────────────────────┐
│ STEP 2: Check L2 (Redis)                                    │
│ cached = redis.get("headache_remedies")                     │
│ if cached:                                                  │
│     MEMORY_CACHE[cache_key] = cached  ← Save to L1          │
│     return cached  ← HIT! Return in ~5ms                    │
└─────────────────────────────────────────────────────────────┘
                              │ MISS
                              ▼
┌─────────────────────────────────────────────────────────────┐
│ STEP 3: Query L3 (Database)                                 │
│ result = db.query("""                                       │
│     SELECT r.name, r.description                            │
│     FROM remedies r                                         │
│     JOIN remedy_symptoms rs ON r.id = rs.remedy_id          │
│     JOIN symptoms s ON rs.symptom_id = s.id                 │
│     WHERE s.name = 'headache'                               │
│ """)                                                        │
│                                                             │
│ # Save to L2 (Redis) - expires in 1 hour                    │
│ redis.set("headache_remedies", result, ex=3600)             │
│                                                             │
│ # Save to L1 (Memory)                                       │
│ MEMORY_CACHE["headache_remedies"] = result                  │
│                                                             │
│ return result  ← Return in ~100ms                           │
└─────────────────────────────────────────────────────────────┘
```

---

## Cache Hit vs Cache Miss

### Cache Hit

Data is found in the cache. Fast!

```
Request → Cache → "Found it!" → Response
            ✓
```

### Cache Miss

Data is NOT in cache. Must fetch from slower source.

```
Request → Cache → "Not here..." → Database → Response
            ✗                         ↓
                                 Store in cache
                                 for next time
```

### Hit Rate

The percentage of requests served from cache.

```
Example:
- 1000 requests
- 950 served from cache (hits)
- 50 went to database (misses)

Hit Rate = 950/1000 = 95%

Goal: 90%+ hit rate for high-traffic apps
```

---

## TTL (Time To Live)

### What Is It?

How long data stays in the cache before it's automatically deleted.

### Why Do We Need It?

Data can become **stale** (outdated):

```
Scenario:
1. User asks about diabetes symptoms
2. We cache the response: ["fatigue", "thirst"]
3. Admin adds new symptom: "blurry vision"
4. Cache still has old data!
5. User gets incomplete information

With TTL:
- Cache expires after 1 hour
- Next request fetches fresh data from database
- User gets updated information
```

### Setting TTL

```python
# Redis - expires in 3600 seconds (1 hour)
redis.set("health:diabetes", data, ex=3600)

# Memory cache with TTL
from datetime import datetime, timedelta

CACHE_WITH_TTL = {}

def set_cache(key, value, ttl_seconds=3600):
    expires_at = datetime.now() + timedelta(seconds=ttl_seconds)
    CACHE_WITH_TTL[key] = {
        "value": value,
        "expires_at": expires_at
    }

def get_cache(key):
    if key not in CACHE_WITH_TTL:
        return None

    item = CACHE_WITH_TTL[key]
    if datetime.now() > item["expires_at"]:
        del CACHE_WITH_TTL[key]  # Expired, delete it
        return None

    return item["value"]
```

### Choosing TTL Values

| Data Type | Suggested TTL | Reason |
|-----------|---------------|--------|
| Health issues list | 1-24 hours | Rarely changes |
| Symptom mappings | 1-6 hours | Occasionally updated |
| User sessions | 30 minutes | Security |
| Search results | 5-15 minutes | Can change frequently |
| Static content | 24+ hours | Never changes |

---

## Cache Warming (Pre-loading)

### What Is It?

Loading data into cache BEFORE users request it.

### Real-World Analogy

It's like a restaurant **prepping ingredients** before dinner rush, instead of waiting for orders.

### Why Do It?

```
Without warming:
- First user asks about "diabetes" → Cache miss → Slow (100ms)
- Second user asks about "diabetes" → Cache hit → Fast (1ms)

First user always gets slow response!

With warming:
- App starts up
- Automatically loads top 100 health issues into cache
- First user asks about "diabetes" → Cache hit → Fast (1ms)

Everyone gets fast responses!
```

### Implementation

```python
async def warm_cache():
    """Run this when the application starts"""
    print("Warming cache...")

    # Get most common health issues
    common_issues = await db.fetch("""
        SELECT h.*, array_agg(s.name) as symptoms
        FROM health_issues h
        JOIN health_issue_symptoms hs ON h.id = hs.health_issue_id
        JOIN symptoms s ON hs.symptom_id = s.id
        GROUP BY h.id
        ORDER BY h.search_count DESC
        LIMIT 100
    """)

    # Load into both L1 and L2
    for issue in common_issues:
        key = f"health:{issue['name'].lower()}"

        # L1 - Memory
        MEMORY_CACHE[key] = issue

        # L2 - Redis
        await redis.set(key, json.dumps(issue), ex=3600)

    print(f"Warmed cache with {len(common_issues)} health issues")

# Call when app starts
@app.on_event("startup")
async def startup():
    await warm_cache()
```

---

## Cache Invalidation

### What Is It?

Removing or updating cached data when the source data changes.

### The Famous Quote

> "There are only two hard things in Computer Science: cache invalidation and naming things."
> — Phil Karlton

### Why It's Hard

```
Problem:
1. Cache has: diabetes → symptoms: [fatigue, thirst]
2. Admin updates database: adds "blurry vision"
3. Cache still has old data!
4. Users see wrong information

Solutions:
```

### Strategy 1: TTL (Time-based)

Let cache expire naturally.

```python
# Data auto-expires after 1 hour
redis.set("health:diabetes", data, ex=3600)

# Pros: Simple
# Cons: Data can be stale for up to 1 hour
```

### Strategy 2: Manual Invalidation

Delete cache when data changes.

```python
def update_health_issue(issue_id, new_data):
    # Update database
    db.update("health_issues", issue_id, new_data)

    # Invalidate cache
    cache_key = f"health:{new_data['name'].lower()}"
    redis.delete(cache_key)
    if cache_key in MEMORY_CACHE:
        del MEMORY_CACHE[cache_key]

    print(f"Cache invalidated for {cache_key}")

# Pros: Always fresh data
# Cons: More code, can miss edge cases
```

### Strategy 3: Write-Through Cache

Update cache whenever database is updated.

```python
def update_health_issue(issue_id, new_data):
    # Update database
    db.update("health_issues", issue_id, new_data)

    # Update cache with new data
    cache_key = f"health:{new_data['name'].lower()}"
    redis.set(cache_key, json.dumps(new_data), ex=3600)
    MEMORY_CACHE[cache_key] = new_data

    print(f"Cache updated for {cache_key}")

# Pros: Cache always matches database
# Cons: More writes, complexity
```

---

## Our Project's Caching Strategy

For The Invisible Healer chatbot:

```
┌─────────────────────────────────────────────────────────────┐
│                     RECOMMENDED SETUP                        │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  L1: Memory Cache                                           │
│  ├── Top 50 health issues (pre-warmed)                     │
│  ├── Recent user queries (LRU, max 1000)                   │
│  └── TTL: 10 minutes                                       │
│                                                             │
│  L2: Redis Cache                                            │
│  ├── All health issues with symptoms                       │
│  ├── All remedies with mappings                            │
│  ├── LLM response cache (already exists)                   │
│  └── TTL: 1-6 hours                                        │
│                                                             │
│  L3: Supabase Database                                      │
│  ├── Source of truth                                       │
│  ├── Junction tables for relationships                     │
│  └── Admin panel writes here                               │
│                                                             │
└─────────────────────────────────────────────────────────────┘

Expected Results:
- 95% of requests: L1 hit (<1ms)
- 4% of requests: L2 hit (~5ms)
- 1% of requests: L3 query (~100ms)

Average response time: ~2ms instead of ~100ms
```

---

## Summary

| Layer | What | Speed | Best For |
|-------|------|-------|----------|
| L1 | Memory (dict) | <1ms | Hot data, same server |
| L2 | Redis | 1-5ms | Shared data, medium size |
| L3 | Database | 50-200ms | Source of truth, large data |

**Key Concepts:**
- **Cache Hit:** Data found in cache (fast)
- **Cache Miss:** Data not in cache (slow)
- **TTL:** How long data lives in cache
- **Warming:** Pre-loading cache at startup
- **Invalidation:** Removing stale data

---

## Next Steps

Now that you understand caching, read:
1. [03-Database-Optimization.md](./03-Database-Optimization.md) - Making the database (L3) faster
