<?php

namespace App\Services;

use App\Models\AppConfig;
use Illuminate\Support\Facades\Cache;
use Illuminate\Support\Facades\Http;
use Throwable;

/**
 * Reference Blueprint: Request-scoped memoized service with Cache + DB snapshot fallback
 * and container-synced memory invalidation (prevents N+1 queries and survives cache:clear).
 *
 * Register in AppServiceProvider::register():
 *   $this->app->scoped(ScopedSnapshotService::class);
 */
class ScopedSnapshotService
{
    private const CACHE_KEY = 'external_rates.snapshot.v1';
    private const COOLDOWN_KEY = 'external_rates.cooldown.v1';
    private const SETTINGS_KEY = 'external_rates';

    /** @var array<string, mixed>|null */
    private ?array $snapshotCache = null;

    /** @var array<string, mixed>|null */
    private ?array $configCache = null;

    private bool $configLoaded = false;

    /**
     * @return array<string, mixed>
     */
    public function getSnapshot(): array
    {
        if ($this->snapshotCache !== null) {
            return $this->snapshotCache;
        }

        $cached = Cache::get(self::CACHE_KEY);
        if (is_array($cached) && $cached !== []) {
            return $this->snapshotCache = $cached;
        }

        $dbSnapshot = $this->getConfig()['api_snapshot'] ?? null;
        if (is_array($dbSnapshot) && $dbSnapshot !== []) {
            Cache::put(self::CACHE_KEY, $dbSnapshot, now()->addHours(24));

            return $this->snapshotCache = $dbSnapshot;
        }

        if (! app()->runningUnitTests() && ! Cache::has(self::COOLDOWN_KEY)) {
            Cache::put(self::COOLDOWN_KEY, true, now()->addMinutes(10));
            $fresh = $this->fetchFromRemote();
            if ($fresh !== []) {
                return $this->snapshotCache = $fresh;
            }
        }

        return $this->snapshotCache = [];
    }

    public function flushMemoryCache(bool $syncContainer = true): void
    {
        $this->snapshotCache = null;
        $this->configCache = null;
        $this->configLoaded = false;

        if ($syncContainer && function_exists('app') && app()->resolved(self::class)) {
            $resolved = app(self::class);
            if ($resolved instanceof self && $resolved !== $this) {
                $resolved->flushMemoryCache(false);
            }
        }
    }

    /**
     * @return array<string, mixed>
     */
    private function getConfig(): array
    {
        if ($this->configLoaded) {
            return $this->configCache ?? [];
        }

        $this->configLoaded = true;
        try {
            $cfg = AppConfig::query()->where('key', self::SETTINGS_KEY)->first()?->config;
            $this->configCache = is_array($cfg) ? $cfg : [];
        } catch (Throwable) {
            $this->configCache = [];
        }

        return $this->configCache;
    }

    /**
     * @return array<string, mixed>
     */
    private function fetchFromRemote(): array
    {
        try {
            $res = Http::timeout(10)->retry(2, 500)->get('https://open.er-api.com/v6/latest/USD');
            if (! $res->successful()) {
                return [];
            }

            $payload = ['rates' => $res->json('rates') ?? [], 'updated_at' => now()->toIso8601String()];
            Cache::put(self::CACHE_KEY, $payload, now()->addHours(24));

            $setting = AppConfig::query()->firstOrNew(['key' => self::SETTINGS_KEY]);
            $config = is_array($setting->config) ? $setting->config : [];
            $config['api_snapshot'] = $payload;
            $setting->config = $config;
            $setting->save();

            $this->flushMemoryCache();

            return $payload;
        } catch (Throwable) {
            return [];
        }
    }
}
