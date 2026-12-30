# Automatio for Anki

Fill a field of the selected notes with [Automatio](https://automatio.ai): ask an AI agent, search the web, or read a web page.

## Use

1. Make an API key at https://automatio.ai/integrations?tab=api-keys. Free to start: 1,000 credits, no card.
2. In Anki open **Browse**, select notes, and pick **Notes > Fill a field with Automatio**.
3. Choose what to do, write the request, and pick the field to write into. `{Front}` in the request is replaced by the Front field of each note.

Every note is one call and costs credits. Try a few notes first. An AI can be wrong: check what was written. Edit > Undo takes the whole fill back.

## Your data

For each note, the request (with the field texts you put into it) is sent to automatio.ai with your key. Nothing else from your collection is sent. The key is kept in the add-on's config on your computer. Privacy: https://automatio.ai/privacy

## Licence

MIT
