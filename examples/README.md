# Editable synthetic gallery

`gallery.json` contains all 18 editable questions, protocols, inputs, steps, expected outcomes and limitations. The installed UI loads the packaged equivalent. Edit examples via the project/protocol forms, or use `aetherlab call gallery_load args.json` with `{"id":"EX05"}`. Loading never runs a reference worker. To execute a complete synthetic example deliberately, use `aetherlab gallery exercise EX05 --approve`; this creates actual observed attempts for admitted operations. All example fixtures are synthetic and project-authored (MIT).
