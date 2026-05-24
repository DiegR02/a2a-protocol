# Repository Metadata Standard

Metadata should make repositories easy to scan from the GitHub profile page.

## Description

Descriptions should be short, factual and professional.

Recommended length: 60 to 140 characters.
Maximum length: 160 characters.

## Description Examples

```text
Laravel demo application for managing an online store.
Spring blog application built as a learning project.
K6 performance testing foundation with reusable load test examples.
FiveM NPC template for Lua-based server customization.
Java TCP connection example for socket communication practice.
```

## Topics

Topics should be lowercase kebab-case.

Use three to ten topics when possible.

## Topic Examples By Stack

### Java

```text
java
spring
spring-boot
android
tcp
socket-programming
testing
selenium
```

### PHP / Laravel

```text
php
laravel
online-store
crud
web-application
mysql
```

### JavaScript / Node

```text
javascript
nodejs
template-generator
docx
automation
```

### K6

```text
k6
performance-testing
load-testing
javascript
testing
```

### FiveM / Lua

```text
fivem
lua
template
server-customization
game-scripting
```

## Metadata Output

Each repository should receive structured metadata in the advisor payload:

```json
{
  "description": "...",
  "topics": [],
  "current_name": "...",
  "proposed_name": "...",
  "rename_required": true,
  "source_actions": []
}
```

The publisher may update descriptions, topics and repository names only when the
dedicated publishing flags are enabled.
