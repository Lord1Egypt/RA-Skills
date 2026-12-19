# Cosmo Deployment Models: Cloud vs. Hybrid vs. Self-Hosted

| Model | Router Location | Control Plane & Analytics | Best Fit |
| :--- | :--- | :--- | :--- |
| **Cosmo Cloud** | Customer infra (or managed) | WunderGraph Cloud | Fastest onboarding, zero control-plane ops. |
| **Hybrid (Recommended Enterprise Default)** | Customer VPC / Kubernetes | WunderGraph Cloud (metadata/SDL only by default; payloads stay in VPC unless variable-value telemetry export is explicitly enabled) | Strict data residency without operating ClickHouse/Postgres. |
| **Air-Gapped Self-Hosted** | Customer VPC | Self-hosted Control Plane + ClickHouse + S3/CDN static fallback | Regulated environments with zero external egress. |

## Air-Gapped Notes
- Ensure all schema checks, linting, and local composition run offline via `wg-skills`.
- Store versioned static execution configs in object storage as a fallback if routers cannot reach the control plane at boot.
