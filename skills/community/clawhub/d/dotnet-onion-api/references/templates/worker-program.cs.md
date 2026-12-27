# Worker microservice template (`BackgroundService`)

For `add-worker`. Each worker is its own project.

## `src/{{Solution}}.Workers.{{Worker}}/Program.cs`

```csharp
using {{Solution}}.Application;
using {{Solution}}.Infrastructure;
using {{Solution}}.Workers.{{Worker}};

var builder = Host.CreateApplicationBuilder(args);

builder.Services
    .AddApplication()
    .AddInfrastructure(builder.Configuration);

builder.Services.AddHostedService<Worker>();

var host = builder.Build();
await host.RunAsync();
```

`AddInfrastructure` registers the HTTP-based `UserContext`, which needs `IHttpContextAccessor`, and `AppDbContext` depends on it. A worker has neither, so after `AddInfrastructure` register an `IUserContext` that represents the worker itself.

## `src/{{Solution}}.Workers.{{Worker}}/Worker.cs`

Use the `ExecuteAsync` body for the queue the user chose, and replace the `TODO` with the call into the Application service.

### Azure Service Bus (preferred for transactional work)

```csharp
using Azure.Messaging.ServiceBus;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;

namespace {{Solution}}.Workers.{{Worker}};

public sealed class Worker : BackgroundService
{
    private readonly ILogger<Worker> _logger;
    private readonly ServiceBusClient _client;
    private readonly string _queueName;

    public Worker(ILogger<Worker> logger, IConfiguration config)
    {
        _logger = logger;
        var connString = config.GetConnectionString("ServiceBus")
            ?? throw new InvalidOperationException("ConnectionStrings:ServiceBus required.");
        _queueName = config["Worker:QueueName"]
            ?? throw new InvalidOperationException("Worker:QueueName required.");
        _client = new ServiceBusClient(connString);
    }

    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        await using var processor = _client.CreateProcessor(_queueName, new ServiceBusProcessorOptions
        {
            AutoCompleteMessages = false,
            MaxConcurrentCalls = 1
        });

        processor.ProcessMessageAsync += async args =>
        {
            try
            {
                _logger.LogInformation("Received message {Id}", args.Message.MessageId);

                // TODO: deserialize, call into Application service via DI scope, persist results.
                // Use args.CancellationToken (linked to stoppingToken).

                await args.CompleteMessageAsync(args.Message, args.CancellationToken);
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to process message {Id}", args.Message.MessageId);
                await args.AbandonMessageAsync(args.Message, cancellationToken: args.CancellationToken);
            }
        };

        processor.ProcessErrorAsync += args =>
        {
            _logger.LogError(args.Exception, "Service Bus error from {Source}", args.ErrorSource);
            return Task.CompletedTask;
        };

        await processor.StartProcessingAsync(stoppingToken);
        await Task.Delay(Timeout.Infinite, stoppingToken);
        await processor.StopProcessingAsync(CancellationToken.None);
    }

    public override async Task StopAsync(CancellationToken cancellationToken)
    {
        await _client.DisposeAsync();
        await base.StopAsync(cancellationToken);
    }
}
```

### Azure Storage Queue

```csharp
using Azure.Storage.Queues;
using Azure.Storage.Queues.Models;

protected override async Task ExecuteAsync(CancellationToken stoppingToken)
{
    var queue = new QueueClient(_connectionString, _queueName);
    await queue.CreateIfNotExistsAsync(cancellationToken: stoppingToken);

    while (!stoppingToken.IsCancellationRequested)
    {
        QueueMessage[] messages = await queue.ReceiveMessagesAsync(maxMessages: 10, cancellationToken: stoppingToken);

        if (messages.Length == 0)
        {
            try { await Task.Delay(TimeSpan.FromSeconds(2), stoppingToken); }
            catch (TaskCanceledException) { break; }
            continue;
        }

        foreach (var msg in messages)
        {
            try
            {
                using var scope = _serviceProvider.CreateScope();
                // Resolve scoped services here, dispatch.
                await queue.DeleteMessageAsync(msg.MessageId, msg.PopReceipt, stoppingToken);
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Worker failed processing message {Id}", msg.MessageId);
                // Don't delete — let the queue re-deliver after the visibility timeout.
            }
        }
    }
}
```

In both versions, inject `IServiceProvider` and create a scope per message, so each message gets a fresh `AppDbContext`. On failure, log and leave the message for redelivery; completing or deleting it loses the failure.

## `appsettings.json`

```json
{
  "Logging": {
    "LogLevel": {
      "Default": "Information",
      "Microsoft.Hosting.Lifetime": "Information"
    }
  },
  "ConnectionStrings": {
    "Default": "",
    "ServiceBus": ""
  },
  "Worker": {
    "QueueName": ""
  }
}
```
