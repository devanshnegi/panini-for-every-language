# Meaning contracts: what already exists

**Checked:** 28 December 2026, in the official repositories linked below.

Data can arrive correctly and still be misunderstood. A price of 500 is valid in dollars and in rupees. A meaning contract writes down what the number means, so that two systems can compare notes first.

## What existing standards offer

| Standard | What it already does | What it leaves to you | Checked in |
|---|---|---|---|
| [JSON Schema 2020-12](https://github.com/json-schema-org/json-schema-spec/blob/2020-12/jsonschema-validation.xml) | Types, ranges, lists, patterns, titles and descriptions. `format` can be an annotation, not a check | No keyword for unit, currency, or what is being counted | Validation specification |
| [OpenAPI 3.2.0](https://github.com/OAI/OpenAPI-Specification/blob/main/versions/3.2.0.md) | Describes web APIs, uses JSON Schema, and allows `x-` extensions | Meaning goes in free text or your own extension | Specification, 19 September 2025 |
| [AsyncAPI](https://github.com/asyncapi/spec/blob/master/spec/asyncapi.md) | Describes messages, payload schemas and content types | Same as above | Specification |
| [Protocol Buffers](https://github.com/protocolbuffers/protocolbuffers.github.io/blob/main/content/programming-guides/proto3.md) | Compact typed messages | A number that was never set can be read as zero, unless presence is tracked | proto3 guide |
| [GraphQL](https://github.com/graphql/graphql-spec) | Types, enums, descriptions and custom scalars | Meaning goes in descriptions or a scalar's own specification | Type system chapter |
| [MQTT 5.0](https://docs.oasis-open.org/mqtt/mqtt/v5.0/mqtt-v5.0.html) | Carries messages, and can label the payload's content type | The payload's meaning | **Could not open.** Based on search results only |
| [schema.org](https://github.com/schemaorg/schemaorg/blob/main/data/schema.ttl) | Shared ideas, such as `QuantitativeValue` and `InteractionCounter` | Comparing two systems | Vocabulary file |

**Our conclusion:** do not replace any of them. Put a contract beside your schema, or inside an OpenAPI `x-meaning` extension. Use a schema.org address as the `concept` where one fits.

## Results

Run `python contracts/versus_schema.py`. We chose these examples, so they show what is possible, not how often it happens.

- **14** planted problems passed ordinary validation and were caught by the contracts.
- **No better:** a value missing from the other side's list was caught by both.
- **Worse:** text sent where a number is expected was caught only by ordinary validation. Use both.
- **4** matching pairs were correctly left alone.

## OpenRTB

[OpenRTB 2.6](https://github.com/InteractiveAdvertisingBureau/openrtb2.x/blob/main/2.6.md) is published by IAB Tech Lab under CC BY 3.0. The examples use our own words. Two traps are worth knowing:

- `bidfloor` is a price per thousand, and `bidfloorcur` defaults to US dollars. A seller who thinks in rupees and leaves the currency out sends a very different price.
- One play on a public screen can reach several people. The `qty` object carries that multiplier.

## Limits

- It compares what the contracts say. It does not inspect real data.
- Differently worded definitions are "unknown" unless both name the same `concept`.
- The unit table is small. Unknown units are reported, not guessed. Temperature is left out because it needs more than multiplication.
