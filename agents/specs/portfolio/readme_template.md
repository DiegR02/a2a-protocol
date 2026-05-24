# README Standard

README files should make each repository understandable within one minute.
The target reader is a developer or interviewer evaluating the repository.

## Tone

- Use concise technical English.
- Be specific, but do not invent features.
- If a detail is unknown, mark it as pending review.
- Prefer clarity over marketing language.
- Avoid mentioning automated generation.

## Required Structure

```markdown
# Project Name

## Overview

## Tech Stack

## Features

## Architecture

## Requirements

## Installation

## Usage

## Project Status

## Repository Maintenance
```

## Section Guidance

### Overview

Explain what the project is and why it exists in two or three sentences.

### Tech Stack

List the main language, framework and notable tools.

### Features

List only features that are clearly supported by repository evidence.
Use "Pending review" when uncertain.

### Architecture

Summarize the visible structure of the project. Do not invent architecture.

### Requirements

List runtime requirements if they are visible. Otherwise mark as pending review.

### Installation

Provide setup commands only when they are reliable.

### Usage

Provide usage commands only when entrypoints are clear.

### Project Status

Use one of:

- Active
- Maintained
- Learning project
- Legacy
- Legacy or inactive
- Pending review

### Repository Maintenance

Explain metadata, naming or documentation work that still needs review.

## Output Policy

The workspace pipeline should write the final `README.md` directly on a feature
branch. Human review happens before merging that branch.
