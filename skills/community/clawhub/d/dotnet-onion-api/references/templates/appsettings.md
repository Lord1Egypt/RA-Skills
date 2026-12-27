# `appsettings.json` templates

## `src/{{Solution}}.Api/appsettings.json`

```json
{
  "Logging": {
    "LogLevel": {
      "Default": "Information",
      "Microsoft.AspNetCore": "Warning"
    }
  },
  "ConnectionStrings": {
    "Default": "Server=(localdb)\\MSSQLLocalDB;Database={{Solution}};Trusted_Connection=True;TrustServerCertificate=True"
  },
  "AppSettings": {
    "SecretToken": "REPLACE_ME_WITH_A_LONG_RANDOM_STRING_AT_LEAST_32_CHARS",
    "AllowedOrigins": [ "https://localhost:5173" ]
  }
}
```

## `src/{{Solution}}.Api/appsettings.Development.json`

```json
{
  "Logging": {
    "LogLevel": {
      "Default": "Debug",
      "Microsoft.EntityFrameworkCore.Database.Command": "Information"
    }
  }
}
```

## Strongly-typed binding (in `AddApiServices`)

```csharp
services.AddOptions<AppSettings>()
    .Bind(config.GetSection("AppSettings"))
    .ValidateDataAnnotations()
    .ValidateOnStart();
```

## `AppSettings.cs` POCO (in the Api project, its only consumer)

```csharp
using System.ComponentModel.DataAnnotations;

namespace {{Solution}}.Api.Configuration;

public sealed class AppSettings
{
    [Required, MinLength(32)]
    public string SecretToken { get; set; } = string.Empty;

    public string[] AllowedOrigins { get; set; } = Array.Empty<string>();
}
```

## Secrets

In Development, `SecretToken` comes from User Secrets, never from a committed settings file:

```bash
dotnet user-secrets init --project src/{{Solution}}.Api
dotnet user-secrets set "AppSettings:SecretToken" "<long-random-string>" --project src/{{Solution}}.Api
```

In Production, use environment variables or a secret store. A double underscore binds to nested keys:

```
AppSettings__SecretToken=...
ConnectionStrings__Default=...
```
