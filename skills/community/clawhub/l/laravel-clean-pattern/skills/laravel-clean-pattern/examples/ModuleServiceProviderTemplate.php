<?php

declare(strict_types=1);

namespace App\Shared\Providers;

use Illuminate\Support\Facades\File;
use Illuminate\Support\ServiceProvider;

/**
 * 1. Auto-Discovery Module Registry (Register once in bootstrap/providers.php).
 *
 * Dropping a folder into app/Modules/<Name>/ automatically inserts it;
 * deleting it (or setting false in config/modules.php) cleanly ejects it
 * with zero edits to routes, migrations, translations, or container bindings.
 */
final class ModuleRegistryProvider extends ServiceProvider
{
    public function register(): void
    {
        // Bind safe Null Object fallbacks for any optional cross-module contracts here.
        // An inserted module overrides these bindings in its own ServiceProvider::register().

        $modulesPath = app_path('Modules');
        if (! File::isDirectory($modulesPath)) {
            return;
        }

        /** @var array<string, bool> $toggles */
        $toggles = (array) config('modules.enabled', []);

        foreach (File::directories($modulesPath) as $moduleDir) {
            $moduleName = basename($moduleDir);
            if (($toggles[$moduleName] ?? true) === false) {
                continue;
            }

            $providerClass = "App\\Modules\\{$moduleName}\\Providers\\{$moduleName}ServiceProvider";
            if (class_exists($providerClass)) {
                $this->app->register($providerClass);
            }
        }
    }
}

namespace App\Modules\Orders\Providers;

use App\Modules\Orders\Models\Order;
use App\Modules\Orders\Policies\OrderPolicy;
use App\Modules\Orders\Repositories\Contracts\OrderRepositoryInterface;
use App\Modules\Orders\Repositories\OrderRepository;
use Illuminate\Support\Facades\Gate;
use Illuminate\Support\Facades\Route;
use Illuminate\Support\ServiceProvider;

/**
 * 2. Self-Contained Insertable / Ejectable Module ServiceProvider.
 *
 * Owns 100% of the module's Repository bindings, config, migrations,
 * policies, events, EN/AR translations, and API routes.
 */
final class OrdersServiceProvider extends ServiceProvider
{
    public function register(): void
    {
        $moduleRoot = dirname(__DIR__);

        if (is_file($moduleRoot . '/Config/orders.php')) {
            $this->mergeConfigFrom($moduleRoot . '/Config/orders.php', 'orders');
        }

        $this->app->bind(
            OrderRepositoryInterface::class,
            OrderRepository::class,
        );
    }

    public function boot(): void
    {
        $moduleRoot = dirname(__DIR__);

        Gate::policy(Order::class, OrderPolicy::class);

        $this->loadMigrationsFrom($moduleRoot . '/Database/Migrations');
        $this->loadTranslationsFrom($moduleRoot . '/Lang', 'orders');

        Route::middleware('api')
            ->prefix('api/v1')
            ->group($moduleRoot . '/Routes/api.php');
    }
}
