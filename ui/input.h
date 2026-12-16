/* Impossible UI: shared node-to-device transform mapping and pointer hit-testing. Portable. */
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "draw.h"
#include "focus.h"
#include "transform.h"
#include "tree.h"

#ifdef __cplusplus
extern "C" {
#endif

/* Maximum number of simultaneous active pointer/touch contacts tracked by im_input_router. */
#define IM_INPUT_MAX_CONTACTS 16

/* Keyboard modifier bitmask for portable input events. */
#define IM_INPUT_MOD_SHIFT  0x01u
#define IM_INPUT_MOD_CTRL   0x02u
#define IM_INPUT_MOD_ALT    0x04u
#define IM_INPUT_MOD_TURKIC 0x08u

/* Portable virtual key constants matching Windows VK_* codes for core navigation keys. */
#define IM_VK_TAB    0x09
#define IM_VK_RETURN 0x0D
#define IM_VK_MENU   0x12
#define IM_VK_ESCAPE 0x1B
#define IM_VK_SPACE  0x20
#define IM_VK_LEFT   0x25
#define IM_VK_UP     0x26
#define IM_VK_RIGHT  0x27
#define IM_VK_DOWN   0x28

/* Portable pointer device kind. */
typedef enum im_pointer_device {
    IM_DEVICE_MOUSE = 0,
    IM_DEVICE_TOUCH = 1,
    IM_DEVICE_PEN   = 2
} im_pointer_device;

/* Field validity bitmask carried on im_input_event.pointer_valid_mask and im_event.pointer_valid_mask. */
#ifndef IM_POINTER_HAS_PRESSURE
#define IM_POINTER_HAS_PRESSURE  0x01u
#define IM_POINTER_HAS_TILT_X    0x02u
#define IM_POINTER_HAS_TILT_Y    0x04u
#define IM_POINTER_HAS_PEN_FLAGS 0x08u
#endif

/* Pen state flags carried on im_input_event.pen_flags and im_event.pen_flags. */
#ifndef IM_PEN_FLAG_BARREL
#define IM_PEN_FLAG_BARREL     0x01u
#define IM_PEN_FLAG_INVERTED   0x02u
#define IM_PEN_FLAG_ERASER     0x04u
#define IM_PEN_FLAG_IN_CONTACT 0x08u
#endif

/* Portable input event kind routed through im_input_router. */
typedef enum im_input_event_kind {
    IM_INPUT_POINTER_MOVE = 0,
    IM_INPUT_POINTER_DOWN,
    IM_INPUT_POINTER_UP,
    IM_INPUT_POINTER_CANCEL,
    IM_INPUT_POINTER_WHEEL,
    IM_INPUT_KEY_DOWN,
    IM_INPUT_KEY_UP,
    IM_INPUT_TEXT,
    IM_INPUT_DPI_CHANGED,
    IM_INPUT_APPEARANCE_CHANGED,
    IM_INPUT_FOCUS_LOST
} im_input_event_kind;

/* Portable input event delivered to im_input_route. */
typedef struct im_input_event {
    im_input_event_kind kind;
    im_pointer_device device;
    uint32_t pointer_id;  /* 0 for mouse, Windows pointerId for touch */
    im_fixed dev_x;       /* device pixels in 16.16 fixed point */
    im_fixed dev_y;       /* device pixels in 16.16 fixed point */
    int32_t wheel_dx;     /* signed horizontal wheel delta (120 per detent) */
    int32_t wheel_dy;     /* signed vertical wheel delta (120 per detent) */
    int32_t key;          /* virtual key code for KEY_DOWN / KEY_UP */
    uint32_t codepoint;   /* Unicode scalar for IM_INPUT_TEXT */
    uint32_t mods;        /* IM_INPUT_MOD_* bitmask */
    im_fixed new_scale;   /* new DPI scale in 16.16 for IM_INPUT_DPI_CHANGED */
    uint32_t timestamp_ms; /* monotonic event timestamp in ms for double-click detection (0 = unset) */
    uint32_t pointer_valid_mask; /* IM_POINTER_HAS_* validity bits for pressure, tilt, and pen_flags */
    uint32_t pressure;           /* 0..1024 normalized pressure when IM_POINTER_HAS_PRESSURE is set */
    int32_t tilt_x;              /* -90..90 degrees X tilt when IM_POINTER_HAS_TILT_X is set */
    int32_t tilt_y;              /* -90..90 degrees Y tilt when IM_POINTER_HAS_TILT_Y is set */
    uint32_t pen_flags;          /* IM_PEN_FLAG_* bitmask when IM_POINTER_HAS_PEN_FLAGS is set */
    bool wheel_is_precise;       /* true for high-resolution wheel or precision touchpad sub-detent deltas */
} im_input_event;

/* High-level outcome reported by im_input_route for deterministic testing and control wiring. */
typedef enum im_input_outcome {
    IM_INPUT_OUTCOME_NONE = 0,
    IM_INPUT_OUTCOME_HOVER,
    IM_INPUT_OUTCOME_PRESS,
    IM_INPUT_OUTCOME_CLICK,
    IM_INPUT_OUTCOME_CANCEL,
    IM_INPUT_OUTCOME_WHEEL,
    IM_INPUT_OUTCOME_KEY,
    IM_INPUT_OUTCOME_TEXT,
    IM_INPUT_OUTCOME_FOCUS_MOVED,
    IM_INPUT_OUTCOME_ACCESS_KEY,
    IM_INPUT_OUTCOME_DPI,
    IM_INPUT_OUTCOME_APPEARANCE
} im_input_outcome;

/* Bubbling routed event passed to a node handler callback. */
typedef struct im_routed_event {
    im_input_event input;
    im_node *original_target; /* deepest hit or focused node where routing began */
    im_node *current_target;  /* current node receiving the event along the bubble chain */
    im_fixed local_x;         /* node-local logical X for pointer events */
    im_fixed local_y;         /* node-local logical Y for pointer events */
    bool handled;             /* handler sets true (or returns true) to stop bubbling and default actions */
} im_routed_event;

/* Per-contact capture record for mouse (pointer_id=0) and simultaneous touch contacts. */
typedef struct im_pointer_contact {
    bool active;
    im_pointer_device device;
    uint32_t pointer_id;
    im_node *captured;         /* actionable target node holding capture */
    im_node *original_target;  /* deepest hit node on down */
    bool pointer_over;         /* true while contact remains inside captured node bounds */
    bool custom_consumed;      /* true when handler consumed PointerDown (cancel still routes; no default click) */
} im_pointer_contact;

/* Result returned from im_input_route describing what happened. */
typedef struct im_input_result {
    im_input_outcome outcome;
    im_node *target;          /* primary target node (clicked, pressed, focused, or wheel/key target) */
    im_node *original_target; /* deepest hit node before template-parent resolution */
    bool handled;             /* true if a handler or default action consumed the event */
    bool needs_repaint;       /* true if visual state or focus changed */
} im_input_result;

/* Optional event handler invoked as each event bubbles from target to root. Return true to mark handled. */
typedef bool (*im_input_handler_fn)(im_routed_event *ev, IM_CONTEXT void *ctx);

/* Internal active-dispatch frame for safe tree mutation during bubbling. */
struct im_input_dispatch_frame;

/* Portable input router coordinating pointer capture, hover, bubbling, keyboard, text, and focus. */
typedef struct im_input_router {
    im_tree *tree;
    im_focus_manager *focus;
    im_fixed scale;
    im_node *hovered;
    im_pointer_contact contacts[IM_INPUT_MAX_CONTACTS];
    im_input_handler_fn handler;
    IM_CONTEXT void *handler_ctx;
    uint32_t click_count;
    im_node *last_clicked;
    uint32_t double_click_ms;
    uint32_t scroll_lines;
    int32_t wheel_accum_y;
    int32_t wheel_accum_x;
    int64_t scroll_rem_x;
    int64_t scroll_rem_y;
    uint32_t last_click_ms;
    uint32_t multi_click_streak;
    bool alt_chord_consumed;
    bool (*gesture_hook)(IM_CONTEXT void *gesture_ctx, const im_input_event *ev, im_fixed dpi_scale);
    void (*gesture_cancel_hook)(IM_CONTEXT void *gesture_ctx, uint32_t pointer_id, uint32_t now_ms);
    IM_CONTEXT void *gesture_ctx;
    struct im_input_dispatch_frame *active_dispatch;
} im_input_router;

/* Compute the shared node-local-to-device affine transform for node at DPI scale (16.16).
   Composes node local origin, node render_transform, RTL-aware absolute_rect offset,
   ancestor render_transform chain, and scale. Returns false if any ancestor is collapsed
   or if transform composition overflows. */
bool im_node_device_transform(const im_node *node, im_fixed scale, im_transform *out);

/* Transform an arbitrary node-local logical rectangle into root logical space using the
   node's and all ancestors' transforms. Returns false if empty, collapsed, or overflowed. */
bool im_node_transformed_local_rect(const im_node *node, im_rect local_rect, im_rect *out_logical);

/* Compute the logical (pre-scale) axis-aligned painted bounding rect of node taking its
   own and all ancestor render_transforms into account, saturating wide bounds to the
   representable 16.16 range so zoomed visible nodes are never dropped. Returns false if
   empty, collapsed, or completely outside the representable 16.16 range. */
bool im_node_transformed_logical_bounds(const im_node *node, im_rect *out_logical);

/* Map a device-pixel pointer (dev_x, dev_y) in 16.16 fixed point back into node-local
   logical coordinates [0, width) x [0, height) at DPI scale. Returns false if any transform
   in the chain is singular or uninvertible. */
bool im_input_to_local(const im_node *node, im_fixed scale,
                       im_fixed dev_x, im_fixed dev_y,
                       im_fixed *out_local_x, im_fixed *out_local_y);

/* Hit-test device-pixel pointer (dev_x, dev_y) in 16.16 fixed point at DPI scale against root
   in front-to-back paint order (reverse child order), skipping collapsed, non-hit-test-visible,
   or singular subtrees and allowing transformed children extending outside their parent to be hit.
   Returns the deepest hit node (and optional local coordinates), or NULL if nothing was hit. */
im_node *im_input_hit_test(im_node *root, im_fixed scale,
                           im_fixed dev_x, im_fixed dev_y,
                           im_fixed *out_local_x, im_fixed *out_local_y);

/* Initialize an input router bound to tree, focus manager, and initial DPI scale (16.16).
   Registers automatic tree detach/destroy/disable cleanup hooks. */
bool im_input_router_init(im_input_router *router, im_tree *tree, im_focus_manager *focus, im_fixed scale);

/* Detach observer hooks and clear all capture/hover state. */
void im_input_router_destroy(im_input_router *router);

/* Install an optional bubbling event handler on router. */
void im_input_router_set_handler(im_input_router *router, im_input_handler_fn fn, IM_CONTEXT void *ctx);

/* Update router's double-click threshold and wheel scroll-lines preference from an im_appearance snapshot. */
void im_input_router_apply_appearance(im_input_router *router, const im_appearance *app);

/* Accumulate a raw wheel delta (120 per detent) on router and convert whole detents into signed scroll lines
   using router->scroll_lines (preserving fractional remainders across high-resolution wheel messages).
   Sets *out_page_scroll=true and returns signed detents when scroll_lines == IM_APPEARANCE_SCROLL_PAGE;
   returns 0 when scroll_lines == 0 or accumulated delta is under one detent. */
int32_t im_input_wheel_lines(im_input_router *router, int32_t wheel_delta, bool *out_page_scroll);

/* Convert raw horizontal and vertical wheel/touchpad deltas (120 per detent) into signed 16.16 fixed-point
   scroll distances on both axes, preserving exact fractional remainders across small high-resolution steps
   and direction reversals. Honours scroll_lines == 0 (no scroll) and IM_APPEARANCE_SCROLL_PAGE (page scroll). */
void im_input_wheel_scroll(im_input_router *router, int32_t raw_dx, int32_t raw_dy, bool precise,
                           im_fixed line_step_px, im_fixed page_step_px,
                           im_fixed *out_scroll_dx, im_fixed *out_scroll_dy, bool *out_page_scroll);

/* Register an optional decoupled gesture arbitration hook (e.g. from im_gesture_attach_router).
   When hook returns true for a pointer event, ordinary click activation is suppressed for that contact. */
void im_input_router_set_gesture_hook(
    im_input_router *router,
    bool (*hook)(IM_CONTEXT void *gesture_ctx, const im_input_event *ev, im_fixed dpi_scale),
    IM_CONTEXT void *gesture_ctx);

/* Register an optional decoupled gesture cancellation hook called when a captured contact is cleared
   by tree teardown or invisibility so the gesture recognizer cancels that contact cleanly. */
void im_input_router_set_gesture_cancel_hook(
    im_input_router *router,
    void (*cancel_hook)(IM_CONTEXT void *gesture_ctx, uint32_t pointer_id, uint32_t now_ms));

/* Mark an active contact as consumed by a timer-driven gesture (such as stationary hold),
   clearing its pressed-over visual state so releasing inside the control does not click. */
void im_input_router_suppress_contact(im_input_router *router, uint32_t pointer_id);

/* Route one portable input event through hit-testing, capture, bubbling, and focus rules. */
im_input_result im_input_route(im_input_router *router, const im_input_event *ev);

/* Return the node currently holding pointer capture for pointer_id (or NULL). */
im_node *im_input_captured_node(const im_input_router *router, uint32_t pointer_id);

/* Return true if pointer_id has an active capture whose pointer is currently inside the captured node. */
bool im_input_is_pressed_inside(const im_input_router *router, uint32_t pointer_id);

/* Draw WinUI's two-ring keyboard focus visual for node onto surface (ported from FocusRectManager.cpp).
   Draws ONLY when node->focus_state == IM_FOCUS_KEYBOARD and node->use_system_focus_visuals is true.
   Preserves zero-radius square corners, adjusts nonzero corners by adjacent FocusVisualMargin edges,
   and honors per-node FocusVisualPrimary/Secondary brush and thickness overrides.
   Returns true if the focus visual was drawn, false if suppressed or empty. */
bool im_input_draw_focus_visual(im_surface *surface, const im_node *node);

#ifdef __cplusplus
}
#endif
