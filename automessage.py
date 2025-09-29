# pip install discord.py openai python-dotenv
import os, random, asyncio, discord
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
DISCORD_BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN")      # bot token (NOT a user token)
OPENAI_API_KEY    = os.getenv("OPENAI_API_KEY")
CHANNEL_ID        = 1364632905862615205                  # your thread/channel

client = OpenAI(api_key=OPENAI_API_KEY)

TOPIC_HINTS = [
    "say hello casually",
    "ask their level (very short)",
    "mention SHARD briefly without tagging",
    "say something short about PlayFarlegacy (no links)",
    "generic small talk, chill vibe",
]

def gen_swag_reply(context_text: str) -> str:
    """
    Generate ONE short reply in casual English internet slang.
    - <= 12 words
    - no emojis, no links, no @mentions
    - no profanity/slurs
    """
    snippet = (context_text or "").strip().replace("\n", " ")[:200]
    r = client.chat.completions.create(
        model="gpt-3.5-turbo",
        temperature=0.95,
        max_tokens=32,
        messages=[
            {
                "role": "system",
                "content": (
                    "You write exactly one short Discord reply (12 words max). "
                    "Casual English internet slang (e.g., yo, sup, fr, ngl, lowkey, bet). "
                    "No emojis, no links, no @mentions, no profanity or slurs."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Reply briefly to: `{snippet}`. "
                    f"Topic hint: {random.choice(TOPIC_HINTS)}"
                ),
            },
        ],
    )
    return r.choices[0].message.content.strip()

def gen_swag_line() -> str:
    """Generate ONE standalone line in casual English internet slang (<=12 words)."""
    r = client.chat.completions.create(
        model="gpt-3.5-turbo",
        temperature=0.95,
        max_tokens=32,
        messages=[
            {
                "role": "system",
                "content": (
                    "Write exactly one short Discord message (12 words max). "
                    "Casual English internet slang (yo, sup, fr, ngl, lowkey, bet). "
                    "No emojis, no links, no @mentions, no profanity or slurs."
                ),
            },
            {"role": "user", "content": f"Topic hint: {random.choice(TOPIC_HINTS)}"},
        ],
    )
    return r.choices[0].message.content.strip()

class MyClient(discord.Client):
    async def on_ready(self):
        print(f"Logged in as {self.user} (ID: {self.user.id})")
        self.loop.create_task(self.poster())

    async def _get_target_channel(self):
        ch = self.get_channel(CHANNEL_ID) or await self.fetch_channel(CHANNEL_ID)
        # If it's a thread, join for visibility
        if isinstance(ch, discord.Thread):
            try:
                await ch.join()
            except Exception:
                pass
        return ch

    async def _pick_random_message(self, ch: discord.abc.Messageable):
        """Pick a random recent message (exclude our own & non-default types)."""
        candidates = []
        async for m in ch.history(limit=100):
            if m.author.id == self.user.id:
                continue
            if m.type != discord.MessageType.default:
                continue
            if not (m.content or "").strip():
                continue
            candidates.append(m)
        return random.choice(candidates) if candidates else None

    async def poster(self):
        await self.wait_until_ready()
        ch = await self._get_target_channel()

        # never ping anyone
        no_mentions = discord.AllowedMentions(
            everyone=False, users=False, roles=False, replied_user=False
        )

        while not self.is_closed():
            try:
                # 50/50: reply vs send
                if random.random() < 0.5:
                    # REPLY mode
                    target = await self._pick_random_message(ch)
                    if target:
                        msg_text = gen_swag_reply(target.content or "")
                        await target.reply(
                            msg_text,
                            allowed_mentions=no_mentions,
                            mention_author=False,
                        )
                        print(f"[reply] -> {target.id}: {msg_text}")
                    else:
                        # fallback to standalone
                        msg_text = gen_swag_line()
                        await ch.send(msg_text, allowed_mentions=no_mentions)
                        print(f"[send-fallback] -> {msg_text}")
                else:
                    # SEND mode (optionally flavor with recent context)
                    ctx = await self._pick_random_message(ch)
                    base = (ctx.content if ctx else "") or ""
                    msg_text = gen_swag_reply(base) if base else gen_swag_line()
                    await ch.send(msg_text, allowed_mentions=no_mentions)
                    print(f"[send] -> {msg_text}")

            except discord.Forbidden:
                print("[Forbidden] Missing permission in the channel/thread.")
            except Exception as e:
                print("[Error]", e)

            await asyncio.sleep(random.randint(60, 70))

if __name__ == "__main__":
    # zero intents (not specifying any)
    client_bot = MyClient()
    if not DISCORD_BOT_TOKEN or not OPENAI_API_KEY:
        raise SystemExit("Set DISCORD_BOT_TOKEN and OPENAI_API_KEY in .env")
    client_bot.run(DISCORD_BOT_TOKEN)
