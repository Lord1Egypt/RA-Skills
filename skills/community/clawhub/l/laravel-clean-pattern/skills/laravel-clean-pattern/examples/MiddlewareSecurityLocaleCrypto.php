<?php

declare(strict_types=1);

namespace App\Examples\Middleware;

use Closure;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Http\Response as LaravelResponse;
use Illuminate\Support\Facades\Crypt;
use RuntimeException;
use Symfony\Component\HttpFoundation\BinaryFileResponse;
use Symfony\Component\HttpFoundation\Response;
use Symfony\Component\HttpFoundation\StreamedResponse;
use Throwable;

/*
|--------------------------------------------------------------------------
| 1. Multi-Language Locale Middleware
|--------------------------------------------------------------------------
*/
final class SetAppLocale
{
    public function handle(Request $request, Closure $next): Response
    {
        $raw = (string) (
            $request->header('X-App-Locale')
            ?: $request->query('lang')
            ?: $request->header('Accept-Language', 'en')
        );

        $locale = str_starts_with(strtolower(trim($raw)), 'ar') ? 'ar' : 'en';
        app()->setLocale($locale);

        return $next($request);
    }
}

/*
|--------------------------------------------------------------------------
| 2. Baseline Security Headers Middleware
|--------------------------------------------------------------------------
*/
final class SecurityHeaders
{
    public function handle(Request $request, Closure $next): Response
    {
        /** @var Response $response */
        $response = $next($request);

        $response->headers->set('X-Frame-Options', 'SAMEORIGIN');
        $response->headers->set('X-Content-Type-Options', 'nosniff');
        $response->headers->set('Referrer-Policy', 'strict-origin-when-cross-origin');
        $response->headers->set('Permissions-Policy', 'camera=(), microphone=(), geolocation=()');

        if ($request->isSecure()) {
            $response->headers->set('Strict-Transport-Security', 'max-age=31536000; includeSubDomains');
        }

        return $response;
    }
}

/*
|--------------------------------------------------------------------------
| 3. AES-256-GCM Browser Payload Crypto Service (SRP)
|--------------------------------------------------------------------------
*/
final class BrowserResponseCrypto
{
    public const CIPHER = 'aes-256-gcm';
    public const HEADER_REQUEST = 'X-Encrypted-Response';
    public const HEADER_TOKEN = 'X-Transport-Token';
    public const HEADER_RESPONSE = 'X-Response-Encrypted';
    public const TOKEN_TTL_SECONDS = 86400;

    /** @return array{key: string, token: string} */
    public function issueBrowserBundle(): array
    {
        $rawKey = random_bytes(32);
        $encodedKey = base64_encode($rawKey);

        $token = Crypt::encryptString(json_encode([
            'k' => $encodedKey,
            'exp' => time() + self::TOKEN_TTL_SECONDS,
        ], JSON_THROW_ON_ERROR));

        return [
            'key' => $encodedKey,
            'token' => $token,
        ];
    }

    public function resolveKeyFromToken(?string $token): ?string
    {
        if (! is_string($token) || trim($token) === '') {
            return null;
        }

        try {
            $decoded = json_decode(Crypt::decryptString(trim($token)), true, 512, JSON_THROW_ON_ERROR);
            if (! is_array($decoded) || (int) ($decoded['exp'] ?? 0) < time()) {
                return null;
            }

            $rawKey = base64_decode((string) ($decoded['k'] ?? ''), true);

            return (is_string($rawKey) && strlen($rawKey) === 32) ? $rawKey : null;
        } catch (Throwable) {
            return null;
        }
    }

    /** Encrypts plaintext into base64(12-byte IV || ciphertext || 16-byte GCM tag). */
    public function encryptPayload(string $plaintext, string $rawKey): string
    {
        $iv = random_bytes(12);
        $tag = '';
        $ciphertext = openssl_encrypt(
            $plaintext,
            self::CIPHER,
            $rawKey,
            OPENSSL_RAW_DATA,
            $iv,
            $tag,
            '',
            16
        );

        if ($ciphertext === false || strlen($tag) !== 16) {
            throw new RuntimeException('Failed to encrypt browser response payload.');
        }

        return base64_encode($iv . $ciphertext . $tag);
    }
}

/*
|--------------------------------------------------------------------------
| 4. Opt-In Encrypted JSON Response Middleware
|--------------------------------------------------------------------------
*/
final readonly class EncryptBrowserResponses
{
    public function __construct(
        private BrowserResponseCrypto $crypto,
    ) {}

    public function handle(Request $request, Closure $next): Response
    {
        $wantsEncryption = $request->header(BrowserResponseCrypto::HEADER_REQUEST) === '1';
        $rawKey = $wantsEncryption
            ? $this->crypto->resolveKeyFromToken($request->header(BrowserResponseCrypto::HEADER_TOKEN))
            : null;

        /** @var Response $response */
        $response = $next($request);

        if (! $rawKey || $this->shouldSkip($request, $response)) {
            return $response;
        }

        $content = $response->getContent();
        if (! is_string($content) || $content === '') {
            return $response;
        }

        $encryptedResponse = new LaravelResponse(
            $this->crypto->encryptPayload($content, $rawKey),
            $response->getStatusCode(),
        );

        foreach ($response->headers->allPreserveCaseWithoutCookies() as $name => $values) {
            if (in_array(strtolower($name), ['content-type', 'content-length'], true)) {
                continue;
            }
            $encryptedResponse->headers->set($name, $values);
        }

        foreach ($response->headers->getCookies() as $cookie) {
            $encryptedResponse->headers->setCookie($cookie);
        }

        $encryptedResponse->headers->set('Content-Type', 'application/octet-stream');
        $encryptedResponse->headers->set(BrowserResponseCrypto::HEADER_RESPONSE, '1');
        $encryptedResponse->headers->set('Cache-Control', 'no-store, no-cache, must-revalidate, private');
        $encryptedResponse->headers->set('Vary', BrowserResponseCrypto::HEADER_REQUEST);

        return $encryptedResponse;
    }

    private function shouldSkip(Request $request, Response $response): bool
    {
        $telescopePath = ltrim((string) config('telescope.path', 'telescope'), '/');
        if ($request->is('admin*') || $request->is('livewire*') || $request->is($telescopePath . '*')) {
            return true;
        }

        if ($response instanceof BinaryFileResponse || $response instanceof StreamedResponse) {
            return true;
        }

        if ($response->getStatusCode() === 204) {
            return true;
        }

        $contentType = strtolower((string) $response->headers->get('Content-Type', ''));

        return ! ($response instanceof JsonResponse || str_contains($contentType, 'application/json'));
    }
}
