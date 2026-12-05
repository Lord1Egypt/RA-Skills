<?php

/**
 * Reference Blueprint: Contract + Repository + Thin Controller + AppServiceProvider Binding.
 * Copy and adapt <Domain> for your feature.
 */

// 1. app/Repositories/Contracts/OrderRepositoryInterface.php
namespace App\Repositories\Contracts;

use App\Models\Order;
use App\Models\User;

interface OrderRepositoryInterface
{
    /**
     * @param  array<string, mixed>  $validated
     * @return array{code: int, order?: Order, message?: string}
     */
    public function createOrder(User $user, array $validated): array;
}

// 2. app/Repositories/OrderRepository.php
namespace App\Repositories;

use App\Models\Order;
use App\Models\User;
use App\Repositories\Contracts\OrderRepositoryInterface;
use Illuminate\Support\Facades\DB;

class OrderRepository implements OrderRepositoryInterface
{
    public function createOrder(User $user, array $validated): array
    {
        return DB::transaction(function () use ($user, $validated): array {
            $order = Order::create([
                'user_id' => $user->id,
                'total_cents' => (int) $validated['total_cents'],
            ]);

            return ['code' => 201, 'order' => $order->fresh()];
        });
    }
}

// 3. app/Providers/AppServiceProvider.php (inside register())
// $this->app->bind(OrderRepositoryInterface::class, OrderRepository::class);

// 4. app/Http/Controllers/Api/V1/OrderController.php
namespace App\Http\Controllers\Api\V1;

use App\Http\Controllers\Controller;
use App\Http\Requests\Api\StoreOrderRequest;
use App\Repositories\Contracts\OrderRepositoryInterface;
use Illuminate\Http\JsonResponse;

class OrderController extends Controller
{
    public function __construct(
        private OrderRepositoryInterface $orders
    ) {
    }

    public function store(StoreOrderRequest $request): JsonResponse
    {
        $result = $this->orders->createOrder($request->authenticatedUser(), $request->validated());

        if ($result['code'] !== 201) {
            return $this->jsonError($result['message'] ?? __('messages.error'), $result['code']);
        }

        return $this->jsonCreated($result['order'], __('messages.order_created'));
    }
}
