/** Provider + model catalog shared by the UI dropdown and the chat client. */

export type Provider = "openai" | "anthropic";

export interface ModelOption {
  provider: Provider;
  /** Model id sent to the backend. */
  model: string;
  /** Human-friendly label for the dropdown. */
  label: string;
}

export const MODEL_OPTIONS: ModelOption[] = [
  { provider: "openai", model: "gpt-4o-mini", label: "OpenAI · GPT-4o mini" },
  { provider: "openai", model: "gpt-4o", label: "OpenAI · GPT-4o" },
  {
    provider: "anthropic",
    model: "claude-3-5-haiku-latest",
    label: "Anthropic · Claude 3.5 Haiku",
  },
  {
    provider: "anthropic",
    model: "claude-3-5-sonnet-latest",
    label: "Anthropic · Claude 3.5 Sonnet",
  },
];

export const DEFAULT_MODEL = MODEL_OPTIONS[0];

/** Stable key for using a ModelOption in select values and React keys. */
export function modelKey(option: Pick<ModelOption, "provider" | "model">): string {
  return `${option.provider}:${option.model}`;
}
