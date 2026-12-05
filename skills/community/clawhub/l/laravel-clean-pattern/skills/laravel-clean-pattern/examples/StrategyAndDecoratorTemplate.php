<?php

declare(strict_types=1);

namespace App\Examples;

use App\Enums\Currency;
use Illuminate\Support\Facades\Cache;
use Illuminate\Support\ServiceProvider;
use InvalidArgumentException;

/*
|--------------------------------------------------------------------------
| 1. Value Object (Immutable, self-validating)
|--------------------------------------------------------------------------
*/
final readonly class Money
{
    public function __construct(
        public float $amount,
        public Currency $currency,
    ) {
        if ($amount < 0) {
            throw new InvalidArgumentException('Money amount cannot be negative.');
        }
    }

    public function withDiscount(float $percent): self
    {
        $factor = max(0.0, min(100.0, $percent)) / 100.0;

        return new self(round($this->amount * (1.0 - $factor), 2), $this->currency);
    }
}

/*
|--------------------------------------------------------------------------
| 2. Strategy Pattern (Open/Closed + Dependency Inversion)
|--------------------------------------------------------------------------
*/
interface PricingStrategyInterface
{
    public function supports(string $tier): bool;

    public function calculate(Money $basePrice): Money;
}

final readonly class StandardPricingStrategy implements PricingStrategyInterface
{
    public function supports(string $tier): bool
    {
        return $tier === 'standard';
    }

    public function calculate(Money $basePrice): Money
    {
        return $basePrice;
    }
}

final readonly class MemberDiscountPricingStrategy implements PricingStrategyInterface
{
    public function supports(string $tier): bool
    {
        return $tier === 'member';
    }

    public function calculate(Money $basePrice): Money
    {
        return $basePrice->withDiscount(15.0);
    }
}

final readonly class PricingResolver
{
    /** @param iterable<PricingStrategyInterface> $strategies */
    public function __construct(
        private iterable $strategies,
    ) {}

    public function calculateForTier(string $tier, Money $basePrice): Money
    {
        foreach ($this->strategies as $strategy) {
            if ($strategy->supports($tier)) {
                return $strategy->calculate($basePrice);
            }
        }

        throw new InvalidArgumentException("Unsupported pricing tier [{$tier}].");
    }
}

/*
|--------------------------------------------------------------------------
| 3. Decorator Pattern (SRP + OCP + LSP)
|--------------------------------------------------------------------------
*/
interface CatalogReaderInterface
{
    public function findPriceBySlug(string $slug): ?Money;
}

final readonly class CachedCatalogReader implements CatalogReaderInterface
{
    public function __construct(
        private CatalogReaderInterface $inner,
        private int $ttlSeconds = 300,
    ) {}

    public function findPriceBySlug(string $slug): ?Money
    {
        return Cache::remember(
            "catalog:price:{$slug}",
            $this->ttlSeconds,
            fn (): ?Money => $this->inner->findPriceBySlug($slug),
        );
    }
}

/*
|--------------------------------------------------------------------------
| 4. Container Wiring (AppServiceProvider::register)
|--------------------------------------------------------------------------
*/
final class SolidPatternServiceProvider extends ServiceProvider
{
    public function register(): void
    {
        $this->app->tag([
            StandardPricingStrategy::class,
            MemberDiscountPricingStrategy::class,
        ], 'pricing.strategies');

        $this->app->bind(PricingResolver::class, function ($app): PricingResolver {
            return new PricingResolver($app->tagged('pricing.strategies'));
        });

        // Wrap a concrete reader with the caching decorator transparently:
        // $this->app->bind(CatalogReaderInterface::class, fn ($app) =>
        //     new CachedCatalogReader($app->make(EloquentCatalogReader::class))
        // );
    }
}
