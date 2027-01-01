# MailCrawl

![MailCrawl Blood](assets/readme-banner-unnumbered.jpg)

On Apple silicon with macOS 15 or later, install [MailCrawl](https://github.com/TheAngryPit/mailcrawl#install) on the machine your agent uses.

```sh
brew install theangrypit/tap/mailcrawl
mailcrawl --help
```

The skill and CLI have separate versions. Installing this skill does not install the CLI or migrate an archive.

Review [the skill](SKILL.md) before enabling it. Grant access only to the local archive you intend to search. The skill contains no Gmail credentials.

Check `type -a mailcrawl` before accessing an existing archive. Use the verified absolute path from the build when testing from source. Never fall back to another executable found on PATH.
