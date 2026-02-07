import argparse
import asyncio
import json
import logging
import os
from pathlib import Path

logging.getLogger("dspy.primitives.python_interpreter").setLevel(logging.ERROR)

import discord
import dspy
from dotenv import load_dotenv


def create_lm(args):
    with open(args.config) as f:
        config = json.load(f)

    model = config["model"]
    api_key_env_var = config["api_key_env_var"]

    load_dotenv()
    return dspy.LM(
        model,
        model_type="responses",
        api_key=os.getenv(api_key_env_var),
    )


def run_query(file_path, query, lm, verbose=False, max_iterations=10):
    text = Path(file_path).read_text()
    with dspy.context(lm=lm):
        rlm = dspy.RLM(
            signature="context, query -> answer",
            verbose=verbose,
            max_iterations=max_iterations,
        )
        processed_query = f"{query} Give your answer in markdown. Give provide quotations from the book to support your answer. Keep your answers brief and rely mostly on the quotations. When writing Python code DO NOT IMPORT ANYTHING EXCEPT THE re module."
        result = rlm(context=text, query=processed_query)
    return result.answer


def handle_query(args):
    lm = create_lm(args)
    answer = run_query(args.file, args.query, lm, args.verbose, args.iterations)
    print(answer)


def run_bot(args):
    logger = logging.getLogger("discord")
    logger.setLevel(logging.INFO)
    handler = logging.FileHandler(filename="discord.log", encoding="utf-8", mode="a")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    logger.addHandler(handler)

    lm = create_lm(args)

    with open(args.config) as f:
        config = json.load(f)

    books = config["books"]
    choices = [
        discord.app_commands.Choice(name=book["name"], value=book["file"])
        for book in books
    ]

    intents = discord.Intents.default()
    client = discord.Client(intents=intents)
    tree = discord.app_commands.CommandTree(client)

    @tree.command(name="askbook", description="Ask a question about a book")
    @discord.app_commands.describe(
        book="The book to query", question="Your question about the book"
    )
    @discord.app_commands.choices(book=choices)
    async def query_command(
        interaction: discord.Interaction,
        book: discord.app_commands.Choice[str],
        question: str,
    ):
        logger.info("Query from %s: book=%s question=%s", interaction.user, book.name, question)
        await interaction.response.send_message(f"Processing question for book {book.name}: {question}")

        def _run():
            return run_query(book.value, question, lm, args.verbose, args.iterations)

        answer = await asyncio.to_thread(_run)
        logger.info("Query complete for %s: book=%s", interaction.user, book.name)
        await interaction.followup.send(answer)

    @client.event
    async def on_ready():
        await tree.sync()
        logger.info("Bot is ready. Logged in as %s", client.user)

    token = os.getenv("DISCORD_BOT_TOKEN")
    client.run(token)


def main():
    parser = argparse.ArgumentParser(description="Query documents using DSPY RLM")
    subparsers = parser.add_subparsers(dest="command", required=True)

    query_parser = subparsers.add_parser("query", help="Query a text file")
    query_parser.add_argument("file", help="Path to the text file")
    query_parser.add_argument("query", help="Question to ask about the document")
    query_parser.add_argument("--config", default="config.json", help="Path to the books config file")
    query_parser.add_argument("--verbose", action="store_true", help="Enable verbose RLM output")
    query_parser.add_argument("--iterations", type=int, default=10, help="Max number of iterations")

    bot_parser = subparsers.add_parser("bot", help="Run as a Discord bot")
    bot_parser.add_argument("--config", default="config.json", help="Path to the books config file")
    bot_parser.add_argument("--verbose", action="store_true", help="Enable verbose RLM output")
    bot_parser.add_argument("--iterations", type=int, default=10, help="Max number of iterations")

    args = parser.parse_args()

    if args.command == "query":
        handle_query(args)
    elif args.command == "bot":
        run_bot(args)


if __name__ == "__main__":
    main()
