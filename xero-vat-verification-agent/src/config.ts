import "dotenv/config";

export interface Config {
  xeroClientId?: string;
  xeroClientSecret?: string;
  xeroClientBearerToken?: string;
  anthropicApiKey: string;
}

export function loadConfig(): Config {
  const anthropicApiKey = process.env.ANTHROPIC_API_KEY;
  if (!anthropicApiKey) {
    throw new Error("ANTHROPIC_API_KEY environment variable is required");
  }

  const xeroClientId = process.env.XERO_CLIENT_ID;
  const xeroClientSecret = process.env.XERO_CLIENT_SECRET;
  const xeroClientBearerToken = process.env.XERO_CLIENT_BEARER_TOKEN;

  const hasOAuth = xeroClientId && xeroClientSecret;
  const hasBearer = !!xeroClientBearerToken;

  if (!hasOAuth && !hasBearer) {
    throw new Error(
      "Xero credentials are required. Provide either XERO_CLIENT_ID + XERO_CLIENT_SECRET, " +
        "or XERO_CLIENT_BEARER_TOKEN."
    );
  }

  return {
    anthropicApiKey,
    xeroClientId,
    xeroClientSecret,
    xeroClientBearerToken,
  };
}
