// AgentOps — infrastructure for the Employee Benefits Concierge hosted agent.
// Deploys/ensures the chat model deployment used by the agent on an existing
// Microsoft Foundry (AI Services) account. Environment-specific values come from
// the parameter files under ./environments/.

@description('Name of the existing Microsoft Foundry (AI Services) account.')
param foundryAccountName string

@description('Azure region for resources.')
param location string = resourceGroup().location

// Interim default (2026-12-15): GPT 6.2 project Responses can return empty output
// (https://github.com/Azure/azure-sdk-for-python/issues/49169), so the agent uses gpt-6.1-sol.
@description('Chat model to deploy for the agent.')
param modelName string = 'gpt-6.1-sol'

@description('Model version.')
param modelVersion string = '2026-09-29'

@description('Provisioned capacity (thousands of tokens per minute).')
param capacity int = 10

resource account 'Microsoft.CognitiveServices/accounts@2024-10-01' existing = {
  name: foundryAccountName
}

resource modelDeployment 'Microsoft.CognitiveServices/accounts/deployments@2024-10-01' = {
  parent: account
  name: modelName
  sku: {
    name: 'DataZoneStandard'
    capacity: capacity
  }
  properties: {
    model: {
      format: 'OpenAI'
      name: modelName
      version: modelVersion
    }
  }
}

output modelDeploymentName string = modelDeployment.name
output location string = location
