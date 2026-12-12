#!/bin/bash
# Initialize a new Checkly monitoring project

set -e

PROJECT_NAME="${1:-my-monitoring-project}"

echo "🚀 Creating Checkly monitoring project: $PROJECT_NAME" >&2

# Create the project with an exact CLI version. The create-checkly initializer and
# `checkly init` are avoided: both write a floating "checkly": "latest" dependency.
mkdir -p "$PROJECT_NAME"
cd "$PROJECT_NAME"

npm init -y > /dev/null
npm install --save-dev --save-exact checkly@10.10.0
mkdir -p __checks__

if [ ! -f checkly.config.ts ]; then
  cat > checkly.config.ts <<'CONFIG'
import { defineConfig } from 'checkly'

export default defineConfig({
  projectName: 'My Application Monitoring',
  logicalId: 'my-app-prod',
  checks: {
    frequency: 5,
    locations: ['us-east-1', 'eu-west-1'],
    runtimeId: '2025.04',
    checkMatch: '**/__checks__/**/*.check.{js,ts}',
    browserChecks: { testMatch: '**/__checks__/**/*.spec.{js,ts}' },
  },
})
CONFIG
fi

echo "✅ Project created successfully!" >&2
echo "" >&2
echo "Next steps:" >&2
echo "  cd $PROJECT_NAME" >&2
echo "  edit checkly.config.ts (projectName, logicalId)" >&2
echo "  npx --no-install checkly login" >&2
echo "  npx --no-install checkly test" >&2
echo "  npx --no-install checkly deploy" >&2
