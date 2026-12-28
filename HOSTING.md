# Hosting the connector

Web assistants need a public `https://` address on the standard port.

```bash
docker build -t langrules .
docker run -p 8000:8000 -e LANGRULES_HOSTS=your-host.example langrules
```

`LANGRULES_HOSTS` must be your public host name, or requests are refused. Put the service behind HTTPS and add a rate limit. The server has no sign-in, only reads, and saves nothing itself, though your host may log requests.

Then add `https://your-host.example/mcp` in the assistant's custom connector settings. Which plans allow this changes, so check [Claude's guide](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp) and [ChatGPT's guide](https://help.openai.com/en/articles/12584461).
