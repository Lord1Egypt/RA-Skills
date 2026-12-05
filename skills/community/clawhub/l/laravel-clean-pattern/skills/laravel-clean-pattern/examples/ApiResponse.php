<?php

namespace App\Support;

use Illuminate\Http\JsonResponse;

final class ApiResponse
{
    /**
     * @param  array<string, mixed>  $extra
     */
    public static function success(
        mixed $data = null,
        ?string $message = null,
        int $status = 200,
        array $extra = [],
        bool $includeData = true,
    ): JsonResponse {
        $payload = ['success' => true];

        if ($message !== null && $message !== '') {
            $payload['message'] = $message;
        }

        if ($includeData) {
            $payload['data'] = $data;
        }

        return response()->json(array_merge($payload, $extra), $status);
    }

    /**
     * @param  array<string, mixed>  $extra
     */
    public static function error(
        string $message,
        int $status = 422,
        mixed $data = null,
        array $extra = [],
    ): JsonResponse {
        $payload = [
            'success' => false,
            'message' => $message,
        ];

        if ($data !== null) {
            $payload['data'] = $data;
        }

        return response()->json(array_merge($payload, $extra), $status);
    }
}
