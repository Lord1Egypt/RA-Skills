# Kaggle access policy

An access policy limits which endpoints Kaggle connections may call through Maton. Change it only when the user asks; see the Connections section of SKILL.md. Also at https://docs.maton.ai/kaggle#permissions.

## Read-only access policy

The rules the Maton console saves when the user picks **Read** for Kaggle: its 93 read-only endpoints. Endpoints Maton has found to return credentials, start jobs, or spend credits are left out; a few reads that can change state or return a secret depending on their parameters stay in, and their descriptions say how. Save them as `policy.json` and pass `--access-policy-file policy.json` to `maton connection create` or `maton connection update`; trim or extend them when the user wants narrower or wider access.

```bash
maton connection create kaggle --access-policy-file policy.json
maton connection update {connection_id} --access-policy-file policy.json
```

```json
{
  "allow": [
    {"method": "POST", "path": "v1/agents.AgentsApiService/GetAgent"},
    {"method": "POST", "path": "v1/agents.AgentsApiService/GetHarness"},
    {"method": "POST", "path": "v1/agents.AgentsApiService/GetHarnessVersion"},
    {"method": "POST", "path": "v1/agents.AgentsApiService/ListAgents"},
    {"method": "POST", "path": "v1/agents.AgentsApiService/ListHarnesses"},
    {"method": "POST", "path": "v1/benchmarks.BenchmarkTasksApiService/ApiGetBenchmarkSchedulerStatus"},
    {"method": "POST", "path": "v1/benchmarks.BenchmarkTasksApiService/DownloadBenchmarkTaskRunOutput"},
    {"method": "POST", "path": "v1/benchmarks.BenchmarkTasksApiService/GetBenchmarkTask"},
    {"method": "POST", "path": "v1/benchmarks.BenchmarkTasksApiService/GetBenchmarkTaskQuota"},
    {"method": "POST", "path": "v1/benchmarks.BenchmarkTasksApiService/GetBenchmarkTaskRunLogs"},
    {"method": "POST", "path": "v1/benchmarks.BenchmarkTasksApiService/ListBenchmarkTaskRuns"},
    {"method": "POST", "path": "v1/benchmarks.BenchmarkTasksApiService/ListBenchmarkTasks"},
    {"method": "POST", "path": "v1/benchmarks.BenchmarksApiService/GetBenchmarkArenaSettings"},
    {"method": "POST", "path": "v1/benchmarks.BenchmarksApiService/GetBenchmarkLeaderboard"},
    {"method": "POST", "path": "v1/benchmarks.BenchmarksApiService/GetBenchmarkModelVersionConfig"},
    {"method": "POST", "path": "v1/benchmarks.BenchmarksApiService/ListBenchmarkArenaCombinations"},
    {"method": "POST", "path": "v1/benchmarks.BenchmarksApiService/ListBenchmarkModelVersionConfigs"},
    {"method": "POST", "path": "v1/benchmarks.BenchmarksApiService/ListBenchmarkModels"},
    {"method": "POST", "path": "v1/benchmarks.BenchmarksApiService/ListBenchmarkVersionAgentMappings"},
    {"method": "POST", "path": "v1/competitions.CompetitionApiService/DownloadDataFile"},
    {"method": "POST", "path": "v1/competitions.CompetitionApiService/DownloadDataFiles"},
    {"method": "POST", "path": "v1/competitions.CompetitionApiService/DownloadLeaderboard"},
    {"method": "POST", "path": "v1/competitions.CompetitionApiService/DownloadSubmission"},
    {"method": "POST", "path": "v1/competitions.CompetitionApiService/GetCompetition"},
    {"method": "POST", "path": "v1/competitions.CompetitionApiService/GetCompetitionDataFilesSummary"},
    {"method": "POST", "path": "v1/competitions.CompetitionApiService/GetCompetitionSettings"},
    {"method": "POST", "path": "v1/competitions.CompetitionApiService/GetCompetitionSolutionStatus"},
    {"method": "POST", "path": "v1/competitions.CompetitionApiService/GetEpisodeAgentLogs"},
    {"method": "POST", "path": "v1/competitions.CompetitionApiService/GetEpisodeReplay"},
    {"method": "POST", "path": "v1/competitions.CompetitionApiService/GetLeaderboard"},
    {"method": "POST", "path": "v1/competitions.CompetitionApiService/GetSubmission"},
    {"method": "POST", "path": "v1/competitions.CompetitionApiService/GetSubmissionLimits"},
    {"method": "POST", "path": "v1/competitions.CompetitionApiService/ListCompetitionHosts"},
    {"method": "POST", "path": "v1/competitions.CompetitionApiService/ListCompetitionJudges"},
    {"method": "POST", "path": "v1/competitions.CompetitionApiService/ListCompetitionPages"},
    {"method": "POST", "path": "v1/competitions.CompetitionApiService/ListCompetitionTopics"},
    {"method": "POST", "path": "v1/competitions.CompetitionApiService/ListCompetitions"},
    {"method": "POST", "path": "v1/competitions.CompetitionApiService/ListDataFiles"},
    {"method": "POST", "path": "v1/competitions.CompetitionApiService/ListDataTreeFiles"},
    {"method": "POST", "path": "v1/competitions.CompetitionApiService/ListSubmissionEpisodes"},
    {"method": "POST", "path": "v1/competitions.CompetitionApiService/ListSubmissions"},
    {"method": "POST", "path": "v1/competitions.CompetitionApiService/ListTeamPublicSubmissions"},
    {"method": "POST", "path": "v1/competitions.CompetitionApiService/ListTopicMessages"},
    {"method": "POST", "path": "v1/datasets.DatasetApiService/DownloadDataset"},
    {"method": "POST", "path": "v1/datasets.DatasetApiService/DownloadDatasetRaw"},
    {"method": "POST", "path": "v1/datasets.DatasetApiService/GetDataset"},
    {"method": "POST", "path": "v1/datasets.DatasetApiService/GetDatasetFilesSummary"},
    {"method": "POST", "path": "v1/datasets.DatasetApiService/GetDatasetMetadata"},
    {"method": "POST", "path": "v1/datasets.DatasetApiService/GetDatasetStatus"},
    {"method": "POST", "path": "v1/datasets.DatasetApiService/ListDatasetFiles"},
    {"method": "POST", "path": "v1/datasets.DatasetApiService/ListDatasets"},
    {"method": "POST", "path": "v1/datasets.DatasetApiService/ListTreeDatasetFiles"},
    {"method": "POST", "path": "v1/discussions.DiscussionApiService/GetTopic"},
    {"method": "POST", "path": "v1/discussions.DiscussionApiService/ListBenchmarkTopics"},
    {"method": "POST", "path": "v1/discussions.DiscussionApiService/ListComments"},
    {"method": "POST", "path": "v1/discussions.DiscussionApiService/ListDatasetTopics"},
    {"method": "POST", "path": "v1/discussions.DiscussionApiService/ListForums"},
    {"method": "POST", "path": "v1/discussions.DiscussionApiService/ListKernelTopics"},
    {"method": "POST", "path": "v1/discussions.DiscussionApiService/ListModelTopics"},
    {"method": "POST", "path": "v1/discussions.DiscussionApiService/ListTopics"},
    {"method": "POST", "path": "v1/discussions.WriteUpsApiService/GetResolvedWriteUpLinks"},
    {"method": "POST", "path": "v1/competitions.HackathonApiService/ExportHackathonWriteUpsCsv"},
    {"method": "POST", "path": "v1/competitions.HackathonApiService/GetHackathonOverview"},
    {"method": "POST", "path": "v1/competitions.HackathonApiService/GetHackathonWriteUp"},
    {"method": "POST", "path": "v1/competitions.HackathonApiService/ListHackathonTracks"},
    {"method": "POST", "path": "v1/competitions.HackathonApiService/ListHackathonWriteUps"},
    {"method": "POST", "path": "v1/competitions.HackathonService/ExportEnrichedHackathonWriteUpsCsv"},
    {"method": "POST", "path": "v1/kernels.KernelsApiService/DownloadKernelOutput"},
    {"method": "POST", "path": "v1/kernels.KernelsApiService/DownloadKernelOutputZip"},
    {"method": "POST", "path": "v1/kernels.KernelsApiService/GetAcceleratorQuotaStatistics"},
    {"method": "POST", "path": "v1/kernels.KernelsApiService/GetKernel"},
    {"method": "POST", "path": "v1/kernels.KernelsApiService/GetKernelSessionLogsStream"},
    {"method": "POST", "path": "v1/kernels.KernelsApiService/GetKernelSessionStatus"},
    {"method": "POST", "path": "v1/kernels.KernelsApiService/ListKernelFiles"},
    {"method": "POST", "path": "v1/kernels.KernelsApiService/ListKernelSessionOutput"},
    {"method": "POST", "path": "v1/kernels.KernelsApiService/ListKernels"},
    {"method": "POST", "path": "v1/models.ModelApiService/DownloadModelInstanceVersion"},
    {"method": "POST", "path": "v1/models.ModelApiService/GetModel"},
    {"method": "POST", "path": "v1/models.ModelApiService/GetModelInstance"},
    {"method": "POST", "path": "v1/models.ModelApiService/Keys"},
    {"method": "POST", "path": "v1/models.ModelApiService/ListModelGatingUserConsents"},
    {"method": "POST", "path": "v1/models.ModelApiService/ListModelInstanceVersionFiles"},
    {"method": "POST", "path": "v1/models.ModelApiService/ListModelInstanceVersions"},
    {"method": "POST", "path": "v1/models.ModelApiService/ListModelInstances"},
    {"method": "POST", "path": "v1/models.ModelApiService/ListModels"},
    {"method": "POST", "path": "v1/models.ModelApiService/WellKnowEndpoint"},
    {"method": "POST", "path": "v1/models.ModelProxyApiService/GetModelProxyQuotas"},
    {"method": "POST", "path": "v1/common.OperationsService/GetOperation"},
    {"method": "POST", "path": "v1/search.SearchApiService/ListEntities"},
    {"method": "POST", "path": "v1/security.IamService/GetIamPolicy"},
    {"method": "POST", "path": "v1/security.OAuthService/IntrospectToken"},
    {"method": "POST", "path": "v1/users.GroupApiService/ListSynchronizedGroupMemberships"},
    {"method": "POST", "path": "v1/users.GroupApiService/ListUserManagedGroupMemberships"}
  ],
  "deny": []
}
```

## Endpoints

The read endpoints in this policy are listed with descriptions at https://docs.maton.ai/kaggle#permissions. To narrow or widen access, change the rules above; a path is relative to the app, and `{id}` matches one path segment.
