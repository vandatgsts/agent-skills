// SDK-free INLINE ownership example, not a drop-in application service.
// Every loader success must return a fresh object. Call invalidate when policy
// changes; canUse is a current eligibility gate, not an automatic listener.
// No UI, fullscreen presentation, rewards, persistence or automatic refill.
import 'dart:async';
import 'dart:collection';

typedef InlineKey = ({
  String platform,
  String unit,
  String format,
  String variant,
});
typedef _FlightKey = ({String platform, String unit, String format});

class InlineLease<T extends Object> {
  InlineLease._(this._entry);
  final _Entry<T> _entry;
  bool _released = false;
  T get value => _entry.value;
  InlineKey get key => _entry.key;
  bool get released => _released;
  bool get hasImpression => _entry.impressed;
}

class _Entry<T extends Object> {
  _Entry(this.key, this.value, this.loadedAt);
  final InlineKey key;
  final T value;
  final DateTime loadedAt;
  bool impressed = false;
  bool disposed = false;
}

class _Flight {
  _Flight(this.key, this.generation);
  final InlineKey key;
  final int generation;
  final done = Completer<bool>();
}

class _DuplicateOwnership extends StateError {
  _DuplicateOwnership() : super('Value already owned by this cache');
}

class OwnedInlineCache<T extends Object> {
  OwnedInlineCache({
    required this.ttl,
    required this.readyCapacityPerKey,
    required this.poolCapacityPerFormat,
    required DateTime Function() clock,
    required bool Function() canUse,
    required Future<T?> Function(InlineKey key) load,
    required void Function(T value) disposeValue,
  }) : _clock = clock,
       _canUse = canUse,
       _loader = load,
       _disposeValue = disposeValue {
    if (ttl <= Duration.zero ||
        readyCapacityPerKey < 1 ||
        poolCapacityPerFormat < 0) {
      throw ArgumentError('Positive TTL/ready capacity; nonnegative pool cap');
    }
  }

  final Duration ttl;
  final int readyCapacityPerKey;
  final int poolCapacityPerFormat;
  final DateTime Function() _clock;
  final bool Function() _canUse;
  final Future<T?> Function(InlineKey) _loader;
  final void Function(T) _disposeValue;
  final _ready = <InlineKey, ListQueue<_Entry<T>>>{};
  final _pools = <String, ListQueue<_Entry<T>>>{};
  final _leases = HashSet<InlineLease<T>>.identity();
  final _owned = HashMap<T, _Entry<T>>.identity();
  final _flights = <_FlightKey, _Flight>{};
  int _generation = 0;
  bool _disposed = false;

  bool get _allowed => !_disposed && _canUse();
  _FlightKey _group(InlineKey key) =>
      (platform: key.platform, unit: key.unit, format: key.format);

  bool _valid(_Entry<T> entry) {
    final age = _clock().difference(entry.loadedAt);
    return !entry.disposed &&
        !entry.impressed &&
        age >= Duration.zero &&
        age < ttl;
  }

  void _discard(_Entry<T> entry) {
    if (entry.disposed) return;
    entry.disposed = true;
    if (identical(_owned[entry.value], entry)) _owned.remove(entry.value);
    // A disposal failure must not strand other owned objects or flight locks.
    try {
      _disposeValue(entry.value);
    } catch (_) {}
  }

  _Entry<T> _own(InlineKey key, T value, DateTime loadedAt) {
    if (_owned.containsKey(value)) throw _DuplicateOwnership();
    final entry = _Entry(key, value, loadedAt);
    _owned[value] = entry;
    return entry;
  }

  void _prune(ListQueue<_Entry<T>> queue) {
    for (final entry in queue.toList()) {
      if (!_valid(entry)) {
        queue.remove(entry);
        _discard(entry);
      }
    }
  }

  // Explicit bounded enqueue for a caller-owned object, e.g. an external
  // prefetch result. Transfers ownership even when policy rejects the object.
  // Duplicate ownership throws without taking or disposing the existing owner.
  void offer(InlineKey key, T value, {required DateTime loadedAt}) {
    final entry = _own(key, value, loadedAt);
    if (!_allowed || !_valid(entry)) {
      _discard(entry);
      return;
    }
    _put(entry);
  }

  void _put(_Entry<T> entry) {
    final queue = _ready.putIfAbsent(entry.key, ListQueue.new);
    _prune(queue);
    while (queue.length >= readyCapacityPerKey) {
      _discard(queue.removeFirst());
    }
    queue.addLast(entry);
  }

  _Entry<T>? _take(InlineKey key) {
    final ready = _ready[key];
    if (ready != null) {
      _prune(ready);
      if (ready.isNotEmpty) {
        final entry = ready.removeFirst();
        if (ready.isEmpty) _ready.remove(key);
        return entry;
      }
      _ready.remove(key);
    }
    final pool = _pools[key.format];
    if (pool == null) return null;
    _prune(pool);
    for (final entry in pool.toList()) {
      if (entry.key == key) {
        pool.remove(entry);
        if (pool.isEmpty) _pools.remove(key.format);
        return entry;
      }
    }
    if (pool.isEmpty) _pools.remove(key.format);
    return null;
  }

  // Explicit warm only. A capacity is an upper bound, not a fill target.
  Future<bool> warm(InlineKey key) => _loadToCache(key);

  Future<bool> _loadToCache(InlineKey key) {
    if (!_allowed) return Future.value(false);
    final ready = _ready[key];
    if (ready != null) {
      _prune(ready);
      if (ready.isNotEmpty) return Future.value(true);
    }
    final generation = _generation;
    final group = _group(key);
    final existing = _flights[group];
    if (existing != null) {
      if (existing.key == key && existing.generation == generation) {
        return existing.done.future;
      }
      return existing.done.future.then((_) {
        if (!_allowed || generation != _generation) return false;
        return _loadToCache(key);
      });
    }
    final flight = _Flight(key, generation);
    _flights[group] = flight;
    unawaited(_run(group, flight));
    return flight.done.future;
  }

  Future<void> _run(_FlightKey group, _Flight flight) async {
    var loaded = false;
    try {
      final value = await _loader(flight.key);
      if (value != null) {
        final entry = _own(flight.key, value, _clock());
        if (!_allowed || flight.generation != _generation || !_valid(entry)) {
          _discard(entry);
        } else {
          _put(entry);
          loaded = true;
        }
      }
    } on _DuplicateOwnership catch (error, stack) {
      // Preserve the original owner; never dispose its object on this failure.
      flight.done.completeError(error, stack);
    } catch (_) {
      // Null and loader exceptions are terminal failures for this attempt.
    } finally {
      if (identical(_flights[group], flight)) _flights.remove(group);
      if (!flight.done.isCompleted) flight.done.complete(loaded);
    }
  }

  Future<InlineLease<T>?> acquire(InlineKey key, {Duration? deadline}) async {
    final generation = _generation;
    final elapsed = Stopwatch()..start();
    while (_allowed && generation == _generation) {
      final entry = _take(key);
      if (entry != null) {
        final lease = InlineLease<T>._(entry);
        _leases.add(lease);
        return lease;
      }
      final remaining = deadline == null ? null : deadline - elapsed.elapsed;
      if (remaining != null && remaining <= Duration.zero) return null;
      final result = _loadToCache(key);
      try {
        final loaded = remaining == null
            ? await result
            : await result.timeout(remaining);
        if (!loaded) return null;
      } on TimeoutException {
        return null; // The real flight remains locked until its SDK callback.
      }
      // Another consumer may have taken the result. Only successful contention
      // loops into a new request, giving each consumer a distinct object.
    }
    return null;
  }

  void markImpression(InlineLease<T> lease) {
    final entry = lease._entry;
    if (entry.disposed || !identical(_owned[entry.value], entry)) return;
    entry.impressed = true;
    final pool = _pools[entry.key.format];
    if (pool != null && pool.remove(entry)) {
      _discard(entry);
      if (pool.isEmpty) _pools.remove(entry.key.format);
    }
    // A newer lease of this same entry remains active until its owner releases
    // it. A foreign/stale entry cannot affect a different current owner.
  }

  void release(InlineLease<T> lease) {
    if (!_leases.remove(lease)) return;
    lease._released = true;
    final entry = lease._entry;
    if (!_allowed || !_valid(entry) || poolCapacityPerFormat == 0) {
      _discard(entry);
      return;
    }
    final pool = _pools.putIfAbsent(entry.key.format, ListQueue.new);
    _prune(pool);
    while (pool.length >= poolCapacityPerFormat) {
      _discard(pool.removeFirst());
    }
    pool.addLast(entry);
  }

  void invalidate() {
    _generation++;
    for (final queue in [..._ready.values, ..._pools.values]) {
      for (final entry in queue) {
        _discard(entry);
      }
    }
    _ready.clear();
    _pools.clear();
    for (final lease in _leases) {
      lease._released = true;
      _discard(lease._entry);
    }
    _leases.clear();
    // Do not cancel waiters or remove real request locks. Late results are stale.
  }

  void dispose() {
    if (_disposed) return;
    _disposed = true;
    invalidate();
  }
}
