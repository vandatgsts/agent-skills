import 'dart:async';
import '../assets/ads-cache/owned_inline_cache.dart';

void expect(bool value, String message) {
  if (!value) throw StateError(message);
}

void rejectsDuplicate(void Function() action) {
  var rejected = false;
  try {
    action();
  } on StateError {
    rejected = true;
  }
  expect(rejected, 'duplicate ownership must throw StateError');
}

Future<void> flush() => Future<void>.delayed(Duration.zero);
InlineKey key([String variant = 'a', String unit = 'unit']) =>
    (platform: 'example', unit: unit, format: 'native', variant: variant);

class FakeAd {
  int disposals = 0;
}

class Fixture {
  DateTime now = DateTime.utc(2026);
  bool allowed = true;
  final requests = <InlineKey>[];
  final pending = <Completer<FakeAd?>>[];
  late final cache = OwnedInlineCache<FakeAd>(
    ttl: const Duration(seconds: 10),
    readyCapacityPerKey: 2,
    poolCapacityPerFormat: 1,
    clock: () => now,
    canUse: () => allowed,
    disposeValue: (ad) => ad.disposals++,
    load: (key) {
      requests.add(key);
      final result = Completer<FakeAd?>();
      pending.add(result);
      return result.future;
    },
  );
  void offer(FakeAd ad, [InlineKey? target]) =>
      cache.offer(target ?? key(), ad, loadedAt: now);
}

Future<void> main() async {
  var passed = 0;
  Future<void> check(String name, Future<void> Function() body) async {
    await body();
    print('PASS $name');
    passed++;
  }

  await check('FIFO capacities and idempotent ownership', () async {
    final f = Fixture();
    final ads = List.generate(4, (_) => FakeAd());
    for (final ad in ads.take(3)) {
      f.offer(ad);
    }
    expect(ads.first.disposals == 1, 'ready capacity must evict oldest');
    final a = (await f.cache.acquire(key()))!;
    final b = (await f.cache.acquire(key()))!;
    expect(identical(a.value, ads[1]) && identical(b.value, ads[2]), 'FIFO');
    f.offer(ads[3], key('b', 'other'));
    final c = (await f.cache.acquire(key('b', 'other')))!;
    f.cache.release(a);
    f.cache.release(a);
    f.cache.release(c);
    expect(ads[1].disposals == 1, 'pool cap is per format across keys');
    f.cache.release(b);
    f.cache.dispose();
    f.cache.dispose();
    expect(ads.every((ad) => ad.disposals == 1), 'exactly one disposal');
  });

  await check('exact TTL and negative age in ready and pool', () async {
    final f = Fixture();
    final ads = List.generate(4, (_) => FakeAd());
    f.offer(ads[0]);
    f.now = f.now.add(const Duration(seconds: 10));
    expect(
      await f.cache.acquire(key(), deadline: Duration.zero) == null,
      'TTL',
    );
    final future = f.now.add(const Duration(seconds: 1));
    f.cache.offer(key(), ads[1], loadedAt: future);
    for (var i = 2; i < 4; i++) {
      f.offer(ads[i]);
      f.cache.release((await f.cache.acquire(key()))!);
      f.now = f.now.add(Duration(seconds: i == 2 ? -1 : 10));
      expect(
        await f.cache.acquire(key(), deadline: Duration.zero) == null,
        'pool age',
      );
    }
    expect(ads.every((ad) => ad.disposals == 1), 'invalid entries disposed');
    expect(f.requests.isEmpty, 'zero deadline does not load');
    f.cache.dispose();
  });

  await check('exact-key reuse, impression and no refill', () async {
    final f = Fixture();
    final ad = FakeAd();
    f.offer(ad);
    f.cache.release((await f.cache.acquire(key()))!);
    expect(
      await f.cache.acquire(key('b'), deadline: Duration.zero) == null,
      'variant',
    );
    final reused = (await f.cache.acquire(key()))!;
    expect(identical(reused.value, ad), 'reuse unseen exact key');
    f.cache.markImpression(reused);
    f.cache.release(reused);
    f.cache.release(reused);
    expect(ad.disposals == 1 && f.requests.isEmpty, 'no reuse/refill');
    f.allowed = false;
    expect(!await f.cache.warm(key()), 'blocked warm');
    f.cache.dispose();
  });

  await check('same-flight consumers receive distinct objects', () async {
    final f = Fixture();
    final first = f.cache.acquire(key());
    final second = f.cache.acquire(key());
    expect(f.requests.length == 1, 'same-key flight joins');
    f.pending.first.complete(FakeAd());
    final a = (await first)!;
    await flush();
    expect(f.requests.length == 2, 'contending consumer loads distinct object');
    f.pending.last.complete(FakeAd());
    final b = (await second)!;
    expect(!identical(a.value, b.value), 'never share active ad ownership');
    f.cache.dispose();
    expect(a.released && b.released, 'invalidate active leases');
    expect(a.value.disposals == 1 && b.value.disposals == 1, 'disposed');
  });

  await check('variant requests serialize within the format flight', () async {
    final f = Fixture();
    final a = f.cache.warm(key());
    final b = f.cache.warm(key('b'));
    expect(f.requests.length == 1, 'variant must await real callback');
    f.pending.first.complete(FakeAd());
    expect(await a, 'first success');
    await flush();
    expect(f.requests.length == 2 && f.requests.last.variant == 'b', 'variant');
    f.pending.last.complete(null);
    expect(!await b, 'failure is terminal without automatic retry');
    f.cache.dispose();
  });

  await check('invalidation keeps the real flight lock', () async {
    final f = Fixture();
    final old = f.cache.warm(key());
    f.cache.invalidate();
    final next = f.cache.warm(key());
    expect(f.requests.length == 1, 'invalidation must not release SDK lock');
    final stale = FakeAd();
    f.pending.first.complete(stale);
    expect(!await old && stale.disposals == 1, 'stale generation disposed');
    await flush();
    expect(f.requests.length == 2, 'new generation waits before issuing');
    f.cache.dispose();
    final late = FakeAd();
    f.pending.last.complete(late);
    expect(!await next && late.disposals == 1, 'late disposed');
  });

  await check('caller deadline never cancels the real flight', () async {
    final f = Fixture();
    const wait = Duration(milliseconds: 1);
    final expired = f.cache.acquire(key(), deadline: wait);
    expect(await expired == null && f.requests.length == 1, 'caller times out');
    final next = f.cache.acquire(key());
    expect(f.requests.length == 1, 'retry joins outstanding request');
    f.pending.single.complete(FakeAd());
    final lease = (await next)!;
    expect(f.requests.length == 1 && !lease.released, 'one delivery');
    f.cache.release(lease);
    f.cache.dispose();
    expect(lease.value.disposals == 1, 'released object disposed once');
  });
  await check(
    'duplicate offer preserves ready, leased and pooled owner',
    () async {
      final f = Fixture();
      final ad = FakeAd();
      f.offer(ad);
      rejectsDuplicate(() => f.offer(ad, key('b')));
      final lease = (await f.cache.acquire(key()))!;
      rejectsDuplicate(() => f.offer(ad));
      f.cache.release(lease);
      rejectsDuplicate(() => f.offer(ad));
      final reused = (await f.cache.acquire(key()))!;
      expect(identical(reused.value, ad), 'original owner remains intact');
      expect(
        ad.disposals == 0 && f.requests.isEmpty,
        'no duplicate destruction',
      );
      f.cache.release(reused);
      f.cache.dispose();
      expect(ad.disposals == 1, 'one object, one disposal');
    },
  );

  await check('duplicate loader result preserves the existing owner', () async {
    final f = Fixture();
    final ad = FakeAd();
    f.offer(ad);
    final duplicate = f.cache.warm(key('b'));
    f.pending.single.complete(ad);
    var rejected = false;
    try {
      await duplicate;
    } on StateError {
      rejected = true;
    }
    expect(rejected && ad.disposals == 0, 'reject without disposing owner');
    final lease = (await f.cache.acquire(key()))!;
    expect(identical(lease.value, ad), 'ready object was preserved');
    f.cache.dispose();
    expect(ad.disposals == 1, 'duplicate loader does not double dispose');
  });

  await check('late impression removes a released pooled object', () async {
    final f = Fixture();
    final ad = FakeAd();
    f.offer(ad);
    final old = (await f.cache.acquire(key()))!;
    f.cache.release(old);
    f.cache.markImpression(old);
    f.cache.markImpression(old);
    expect(ad.disposals == 1, 'late impression disposes pool object once');
    expect(
      await f.cache.acquire(key(), deadline: Duration.zero) == null,
      'no reuse',
    );
    f.cache.dispose();
    expect(
      ad.disposals == 1 && f.requests.isEmpty,
      'no refill or double dispose',
    );
  });

  await check(
    'late impression marks a newer lease; foreign cache ignores it',
    () async {
      final f = Fixture();
      final foreign = Fixture();
      final ad = FakeAd();
      f.offer(ad);
      final old = (await f.cache.acquire(key()))!;
      f.cache.release(old);
      final current = (await f.cache.acquire(key()))!;
      foreign.cache.markImpression(old);
      expect(!current.hasImpression, 'foreign cache cannot mutate ownership');
      f.cache.markImpression(old);
      expect(
        current.hasImpression && ad.disposals == 0,
        'active owner is retained',
      );
      f.cache.release(current);
      f.cache.dispose();
      foreign.cache.dispose();
      expect(
        ad.disposals == 1,
        'impressed current lease is disposed on release',
      );
    },
  );

  await check('pool reuse never resets the original load timestamp', () async {
    final f = Fixture();
    final ad = FakeAd();
    f.offer(ad);
    final lease = (await f.cache.acquire(key()))!;
    f.now = f.now.add(const Duration(seconds: 5));
    f.cache.release(lease);
    f.now = f.now.add(const Duration(seconds: 5));
    expect(
      await f.cache.acquire(key(), deadline: Duration.zero) == null,
      'TTL at t10',
    );
    expect(
      ad.disposals == 1 && f.requests.isEmpty,
      'expiry uses t0, not release t5',
    );
    f.cache.dispose();
  });
  print('$passed checks passed');
}
