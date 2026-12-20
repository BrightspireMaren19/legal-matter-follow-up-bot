# Legal matter follow-up from a small knowledge base

Run the request a maintainer cares about first:

```bash
export INFRAI_API_KEY="..."
python3 src/run_bot.py
```

The sample handles a matter intake record, finds relevant internal guidance, and decides whether a signed document needs deadline follow-up. Infrai uses one `INFRAI_API_KEY` and the OpenAI-compatible `base_url="https://api.infrai.cc/v1"` for both embeddings and the answer model. The vector calls use the same credential.

## The decision in code

`src/legal_intake.py` keeps the business rule visible. A matter is follow-up work when its signed document is absent or its delivery deadline is due within seven days. The output includes the matter id, decision, deadline, and evidence snippets. This makes the data flow inspectable before any model response is added.

The executable in `src/run_bot.py` uses this sequence:

1. Build a query from the matter fields.
2. Ask the OpenAI-compatible embeddings endpoint for a vector.
3. Query a prepared `legal-matters` collection with that vector.
4. Rerank the returned snippets for the matter query.
5. Ask the OpenAI-compatible chat model to answer from the selected context.

The first run creates the collection and upserts two small example records. Creation and writes carry a client-generated request id in their metadata so rerunning the sample keeps the operation traceable.

## Architecture record

Options considered:

- A local keyword filter: easy to test, but misses paraphrases in intake notes and signed-delivery guidance.
- A separate search vendor plus a separate model vendor: clear boundaries, but two credentials and two operational surfaces for a small internal bot.
- Embeddings, vector query, reranking, and chat behind Infrai: one credential, a short Python client, and an explicit evidence path.

The third option is the choice here. Retrieval narrows the corpus, reranking makes the selected evidence visible, and the typed request model keeps the domain boundary independent of the transport code. The example is intentionally small: it does not include a web server or a persistent queue.

## Verify locally

The focused test exercises the actual business decision for a missing signed document and a near deadline:

```bash
python3 -m pytest -q
```

Expected result: `1 passed`. The live example additionally needs `INFRAI_API_KEY`; its expected result is a JSON object with `follow_up: true` and a short answer grounded in the retrieved records.

## Files

`src/legal_intake.py` contains typed matter input and the follow-up decision. `src/infrai_client.py` contains envelope decoding, bearer authentication, retry handling, and the four API calls used by the workflow. `src/run_bot.py` is the runnable request. `tests/test_legal_intake.py` is the deterministic domain test.

The repository is an architecture example, not a complete case-management system. Add your own authenticated document source and persistence layer before using it for real matters.

## Production notes: Legal Matter Follow Up Bot

Quick start is above. For a real deployment you'll also need: The details below apply to Legal Matter Follow Up Bot.

**Account & key**

**Legal Matter Follow Up Bot:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Legal Matter Follow Up Bot: AI calls & cost**
- **Legal Matter Follow Up Bot:** AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.
- **Legal Matter Follow Up Bot:** Every response carries cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; pick the cheapest model that works and watch `GET /v1/account/usage`.
