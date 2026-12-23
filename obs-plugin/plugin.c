/* CS2 Chat Translator for OBS Studio (28 and newer, 64-bit Windows).
 *
 * Adds a transparent "CS2 Chat Translation" browser layer to every scene that has a game or window capture. Each scene is
 * handled once, so a layer you delete stays deleted. Tools > "Add CS2 chat translation to this scene" adds it by hand.
 * The layer shows overlay.html from this plugin's data folder; the translator app writes messages.js next to it.
 *
 * Only the few OBS functions used are declared here, so no OBS source tree is needed to build (see build.cmd).
 */
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#define IMPORT __declspec(dllimport)
#define EXPORT __declspec(dllexport)
#define LAYER "CS2 Chat Translation"
#define DONE "cs2_chat_translator_added"

typedef struct obs_module obs_module_t;
typedef struct obs_source obs_source_t;
typedef struct obs_scene obs_scene_t;
typedef struct obs_scene_item obs_sceneitem_t;
typedef struct obs_data obs_data_t;
struct vec2 { float x, y; };
struct source_list { obs_source_t **array; size_t num, capacity; };
struct video_info { const char *graphics_module; uint32_t fps_num, fps_den, base_width, base_height; char rest[256]; };

IMPORT void blog(int level, const char *format, ...);
IMPORT void bfree(void *ptr);
IMPORT char *obs_find_module_file(obs_module_t *module, const char *file);
IMPORT bool obs_get_video_info(struct video_info *info);
IMPORT obs_data_t *obs_data_create(void);
IMPORT void obs_data_release(obs_data_t *data);
IMPORT void obs_data_set_string(obs_data_t *data, const char *name, const char *value);
IMPORT void obs_data_set_int(obs_data_t *data, const char *name, long long value);
IMPORT void obs_data_set_bool(obs_data_t *data, const char *name, bool value);
IMPORT bool obs_data_get_bool(obs_data_t *data, const char *name);
IMPORT obs_source_t *obs_get_source_by_name(const char *name);
IMPORT obs_source_t *obs_source_create(const char *id, const char *name, obs_data_t *settings, obs_data_t *hotkeys);
IMPORT void obs_source_release(obs_source_t *source);
IMPORT const char *obs_source_get_name(const obs_source_t *source);
IMPORT const char *obs_source_get_unversioned_id(const obs_source_t *source);
IMPORT obs_data_t *obs_source_get_private_settings(obs_source_t *source);
IMPORT obs_scene_t *obs_scene_from_source(const obs_source_t *source);
IMPORT obs_sceneitem_t *obs_scene_find_source_recursive(obs_scene_t *scene, const char *name);
IMPORT void obs_scene_enum_items(obs_scene_t *scene, bool (*callback)(obs_scene_t *, obs_sceneitem_t *, void *), void *param);
IMPORT obs_sceneitem_t *obs_scene_add(obs_scene_t *scene, obs_source_t *source);
IMPORT obs_source_t *obs_sceneitem_get_source(const obs_sceneitem_t *item);
IMPORT void obs_sceneitem_set_pos(obs_sceneitem_t *item, const struct vec2 *pos);
IMPORT bool obs_sceneitem_is_group(obs_sceneitem_t *item);
IMPORT void obs_sceneitem_group_enum_items(obs_sceneitem_t *group, bool (*callback)(obs_scene_t *, obs_sceneitem_t *, void *), void *param);
IMPORT void obs_frontend_get_scenes(struct source_list *scenes);
IMPORT obs_source_t *obs_frontend_get_current_scene(void);
IMPORT void obs_frontend_add_tools_menu_item(const char *name, void (*callback)(void *), void *data);
IMPORT void obs_frontend_add_event_callback(void (*callback)(int, void *), void *data);
IMPORT void obs_frontend_remove_event_callback(void (*callback)(int, void *), void *data);

enum { STREAMING_STARTING = 0, RECORDING_STARTING = 4, SCENE_CHANGED = 8, SCENE_LIST_CHANGED = 9, COLLECTION_CHANGED = 13, EXITING = 17 };
/* Values of enum obs_frontend_event in obs-frontend-api.h */
enum { FINISHED_LOADING = 26, COLLECTION_CHANGING = 34 };

static obs_module_t *self;
static bool loaded, collection_busy;

EXPORT void obs_module_set_pointer(obs_module_t *module) { self = module; }
EXPORT uint32_t obs_module_ver(void) { return 28u << 24; }
EXPORT const char *obs_module_name(void) { return "CS2 Chat Translator"; }
EXPORT const char *obs_module_description(void) { return "Shows translated Counter-Strike 2 chat on stream"; }

static bool has_capture(obs_scene_t *scene, obs_sceneitem_t *item, void *found)
{
	(void)scene;
	if (obs_sceneitem_is_group(item)) {
		obs_sceneitem_group_enum_items(item, has_capture, found);
	} else {
		const char *id = obs_source_get_unversioned_id(obs_sceneitem_get_source(item));
		if (id && (!strcmp(id, "game_capture") || !strcmp(id, "window_capture")))
			*(bool *)found = true;
	}
	return !*(bool *)found;
}

/* The one shared layer; the caller releases it. NULL if it cannot be made. */
static obs_source_t *layer(const struct video_info *video)
{
	obs_source_t *source = obs_get_source_by_name(LAYER);
	if (source) {
		const char *id = obs_source_get_unversioned_id(source);
		if (id && !strcmp(id, "browser_source"))
			return source;
		obs_source_release(source); /* the name belongs to something else */
		return NULL;
	}
	char *file = obs_find_module_file(self, "overlay.html"), full[1024];
	bool ok = file && _fullpath(full, file, sizeof(full));
	bfree(file);
	if (!ok) {
		blog(200, "[cs2-chat-translator] overlay.html is missing");
		return NULL;
	}
	for (char *c = full; *c; c++)
		if (*c == '\\')
			*c = '/';
	obs_data_t *settings = obs_data_create();
	obs_data_set_bool(settings, "is_local_file", true);
	obs_data_set_string(settings, "local_file", full);
	obs_data_set_int(settings, "width", video->base_width * 36 / 100);
	obs_data_set_int(settings, "height", video->base_height * 42 / 100);
	obs_data_set_string(settings, "css", "");
	source = obs_source_create("browser_source", LAYER, settings, NULL);
	obs_data_release(settings);
	return source;
}

static void add_to(obs_source_t *scene_source, bool by_hand)
{
	obs_scene_t *scene = obs_scene_from_source(scene_source);
	struct video_info video;
	bool capture = by_hand;
	if (!scene || !obs_get_video_info(&video))
		return;
	obs_data_t *notes = obs_source_get_private_settings(scene_source); /* saved with the scene */
	if (!by_hand && !obs_data_get_bool(notes, DONE))
		obs_scene_enum_items(scene, has_capture, &capture);
	if (capture) {
		bool there = obs_scene_find_source_recursive(scene, LAYER) != NULL;
		if (!there) {
			obs_source_t *source = layer(&video);
			obs_sceneitem_t *item = source ? obs_scene_add(scene, source) : NULL; /* on top */
			if (item) {
				struct vec2 pos = {video.base_width * 0.01f, video.base_height * 0.2f};
				obs_sceneitem_set_pos(item, &pos);
				blog(300, "[cs2-chat-translator] added to scene '%s'", obs_source_get_name(scene_source));
				there = true;
			}
			obs_source_release(source);
		}
		if (there)
			obs_data_set_bool(notes, DONE, true);
	}
	obs_data_release(notes);
}

static void check_scenes(void)
{
	struct source_list scenes = {0};
	obs_frontend_get_scenes(&scenes);
	for (size_t i = 0; i < scenes.num; i++) {
		add_to(scenes.array[i], false);
		obs_source_release(scenes.array[i]);
	}
	bfree(scenes.array);
}

static void on_event(int event, void *data)
{
	(void)data;
	if (event == FINISHED_LOADING)
		loaded = true;
	else if (event == EXITING)
		loaded = false;
	else if (event == COLLECTION_CHANGING)
		collection_busy = true;
	else if (event == COLLECTION_CHANGED)
		collection_busy = false;
	if (loaded && !collection_busy && (event == FINISHED_LOADING || event == COLLECTION_CHANGED || event == SCENE_CHANGED ||
	    event == SCENE_LIST_CHANGED || event == STREAMING_STARTING || event == RECORDING_STARTING))
		check_scenes();
}

static void on_menu(void *data)
{
	(void)data;
	obs_source_t *scene = obs_frontend_get_current_scene();
	add_to(scene, true);
	obs_source_release(scene);
}

EXPORT bool obs_module_load(void)
{
	obs_frontend_add_event_callback(on_event, NULL);
	obs_frontend_add_tools_menu_item("Add CS2 chat translation to this scene", on_menu, NULL);
	return true;
}

EXPORT void obs_module_unload(void) { obs_frontend_remove_event_callback(on_event, NULL); }
