"""Example: wrap an OpenAI client so PII never lands in a prompt or response.

Useful for AI-native products where users paste customer support tickets,
medical notes, or transaction memos into the prompt. Redact on the way out,
detokenize (optionally) on the way in for the small subset your app needs.
"""

import os

from openai import OpenAI
from shroud import Client
from shroud.integrations.openai import wrap


shroud = Client(api_key=os.environ["SHROUD_API_KEY"])
oai = wrap(OpenAI(api_key=os.environ["OPENAI_API_KEY"]), shroud=shroud)

# From here on, oai behaves exactly like the OpenAI SDK. Prompts and
# completions are redacted transparently.

resp = oai.chat.completions.create(
    model="gpt-4o-mini",
    messages=[{
        "role": "user",
        "content": (
            "Draft a follow-up email to Priya Nair (priya@meridianhealth.com) "
            "about her prescription (MRN 8471293) delivered on 2026-06-10."
        ),
    }],
)
print(resp.choices[0].message.content)
# The model receives:
# "Draft a follow-up email to [NAME] ([EMAIL]) about her prescription (MRN
#  [MRN]) delivered on [DATE]."
