# Bookquery RLM

Ask questions about books using an LLM to a Discord bot.

This uses the experimental recursive language models (RLM) implementation in [DSPy](https://dspy.ai/). 

## Setup

Note that DSPy's RLM implementation requires [Deno](https://docs.deno.com/runtime/getting_started/installation/)
to be installed.

Configure your books and model in `config.json`:

```json
{
  "model": "openrouter/stepfun/step-3.5-flash:free",
  "api_key_env_var": "OPENROUTER_API_KEY",
  "books": [
    {"name": "Middlemarch", "file": "books/middlemarch.txt"}
  ]
}
```

Create a `.env` file to put your API keys and Discord bot token:

```
OPENROUTER_API_KEY=your-key-here
DISCORD_BOT_TOKEN=your-token-here
```

## Usage

```bash
uv run python main.py bot
```

The bot registers a `/askbook` slash command. Users pick a book from the configured list and ask a question. Bot logs are written to `discord.log`.

Options: `--verbose`, `--iterations N`, `--config path/to/config.json`

