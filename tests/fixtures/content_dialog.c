#include "command.h"
#include "controls/content_dialog.h"
#include <stdio.h>
#include <string.h>

#define CHECK(x) do { if (!(x)) { fprintf(stderr, "line %d: %s\n", __LINE__, #x); return 1; } } while (0)

typedef struct events {
    char log[64];
    size_t n;
    im_dialog_response click, closing;
    im_dialog_result answer;
    uint64_t token;
    bool abort_click;
} events;

static im_dialog_response observe(im_content_dialog *d, im_dialog_event event, im_dialog_result result,
                                  uint64_t token, void *ctx) {
    events *e=ctx;
    e->log[e->n++]="OBCA"[event];
    e->token=token;
    if (event==IM_DIALOG_CLICK) {
        if (e->abort_click) im_content_dialog_destroy(d);
        return e->click;
    }
    if (event==IM_DIALOG_CLOSING) return e->closing;
    if (event==IM_DIALOG_CLOSED) e->answer=result;
    return IM_DIALOG_ALLOW;
}

static void execute(im_command *cmd, void *parameter, void *ctx) {
    (void)cmd;
    events *e=ctx;
    e->log[e->n++]=*(char *)parameter;
}

static bool query(const im_command *cmd, void *parameter, void *ctx) {
    (void)cmd;
    (void)parameter;
    im_content_dialog *d=ctx;
    return !im_content_dialog_hide(d);
}

static int keys(void) {
    im_dialog_window owner={0};
    im_content_dialog dialog={0};
    events e={0};
    im_dialog_options options={.notify=observe,.ctx=&e,.default_button=IM_DIALOG_DEFAULT_SECONDARY,
        .buttons={{.label="First"},{.label="Next"},{.label="Cancel",.disabled=true}}};
    im_input_event key={.kind=IM_INPUT_KEY_DOWN,.key=9};
    CHECK(im_content_dialog_show(&dialog,&owner,&options)==IM_DIALOG_OK && dialog.focus==IM_DIALOG_SECONDARY);
    CHECK(im_content_dialog_input(&dialog,&key,false) && dialog.focus==IM_DIALOG_PRIMARY);
    key.mods=IM_INPUT_MOD_SHIFT;
    CHECK(im_content_dialog_input(&dialog,&key,false) && dialog.focus==IM_DIALOG_SECONDARY);
    key.mods=0;
    key.key=0x25;
    CHECK(im_content_dialog_input(&dialog,&key,false) && dialog.focus==IM_DIALOG_PRIMARY);
    key.key=13;
    CHECK(im_content_dialog_input(&dialog,&key,true) && owner.current);
    CHECK(im_content_dialog_input(&dialog,&key,false) && !owner.current && e.answer==IM_DIALOG_RESULT_PRIMARY);
    options.content_focusable=true;
    options.buttons[1].disabled=true;
    CHECK(im_content_dialog_show(&dialog,&owner,&options)==IM_DIALOG_OK && dialog.focus==IM_DIALOG_CONTENT);
    CHECK(im_content_dialog_input(&dialog,&key,false) && owner.current);
    key.key=27;
    CHECK(im_content_dialog_input(&dialog,&key,true) && owner.current);
    CHECK(im_content_dialog_input(&dialog,&key,false) && !owner.current && !strcmp(e.log,"OBCAOCA"));
    options.buttons[2].disabled=false;
    options.default_button=IM_DIALOG_DEFAULT_NONE;
    CHECK(im_content_dialog_show(&dialog,&owner,&options)==IM_DIALOG_OK);
    CHECK(im_content_dialog_input(&dialog,&key,false) && !owner.current && !strcmp(e.log,"OBCAOCAOBCA"));
    options.buttons[2].label=NULL;
    CHECK(im_content_dialog_show(&dialog,&owner,&options)==IM_DIALOG_OK);
    CHECK(im_content_dialog_input(&dialog,&key,false) && !owner.current && !strcmp(e.log,"OBCAOCAOBCAOCA"));
    im_command command;
    im_command_init(&command,(im_allocator){0});
    im_command_set_handlers(&command,execute,&e,query,&dialog);
    options.content_focusable=false;
    options.buttons[0].command=&command;
    CHECK(im_content_dialog_show(&dialog,&owner,&options)==IM_DIALOG_OK);
    CHECK(owner.current==&dialog && dialog.focus==IM_DIALOG_PRIMARY);
    CHECK(im_content_dialog_enabled(&dialog,IM_DIALOG_PRIMARY));
    im_content_dialog_destroy(&dialog);
    im_command_destroy(&command);
    return 0;
}

int main(void) {
    CHECK(!keys());
    im_dialog_window owner={0}, other={0};
    events e={0}, second={0};
    im_content_dialog a,b;
    im_content_dialog_init(&a);
    im_content_dialog_init(&b);
    im_command cmd;
    char marker='X';
    im_command_init(&cmd,(im_allocator){0});
    im_command_set_handlers(&cmd,execute,&e,NULL,NULL);
    im_dialog_options spec={.title="Confirm",.content="Delete this item?",.notify=observe,.ctx=&e,
        .buttons={{.label="Delete",.command=&cmd,.parameter=&marker},{.label="Keep"},{.label="Cancel"}}};
    CHECK(im_content_dialog_show(&a,&owner,&spec)==IM_DIALOG_OK);
    spec.ctx=&second;
    CHECK(im_content_dialog_show(&b,&owner,&spec)==IM_DIALOG_ALREADY_OPEN);
    CHECK(owner.current==&a && !second.n);
    CHECK(im_content_dialog_show(&b,&other,&spec)==IM_DIALOG_OK);
    CHECK(im_content_dialog_activate(&b,IM_DIALOG_SECONDARY));
    CHECK(!other.current && owner.current==&a && second.answer==IM_DIALOG_RESULT_SECONDARY);
    CHECK(strcmp(second.log,"OBCA")==0);
    e.click=IM_DIALOG_DEFER;
    CHECK(im_content_dialog_activate(&a,IM_DIALOG_PRIMARY));
    CHECK(!im_content_dialog_activate(&a,IM_DIALOG_PRIMARY) && !im_content_dialog_hide(&a));
    uint64_t click=e.token;
    CHECK(im_content_dialog_complete(&a,click,false));
    CHECK(!im_content_dialog_complete(&a,click,true) && !strcmp(e.log,"OB"));
    CHECK(im_content_dialog_activate(&a,IM_DIALOG_PRIMARY));
    e.closing=IM_DIALOG_DEFER;
    CHECK(im_content_dialog_complete(&a,e.token,true));
    CHECK(!strcmp(e.log,"OBBXC") && owner.current==&a);
    uint64_t closing=e.token;
    CHECK(im_content_dialog_complete(&a,closing,false));
    CHECK(im_content_dialog_activate(&a,IM_DIALOG_PRIMARY));
    CHECK(im_content_dialog_complete(&a,e.token,true));
    CHECK(!im_content_dialog_complete(&a,closing,true));
    CHECK(im_content_dialog_complete(&a,e.token,true));
    CHECK(!owner.current && e.answer==IM_DIALOG_RESULT_PRIMARY && !strcmp(e.log,"OBBXCBXCA"));
    spec.ctx=&e;
    e.closing=IM_DIALOG_ALLOW;
    CHECK(im_content_dialog_show(&a,&owner,&spec)==IM_DIALOG_OK);
    CHECK(!im_content_dialog_complete(&a,closing,true));
    CHECK(im_content_dialog_hide(&a) && e.answer==IM_DIALOG_RESULT_NONE);
    CHECK(im_content_dialog_show(&a,&owner,&spec)==IM_DIALOG_OK);
    e.abort_click=true;
    CHECK(im_content_dialog_activate(&a,IM_DIALOG_PRIMARY));
    CHECK(!owner.current && e.answer==IM_DIALOG_RESULT_NONE);
    CHECK(!im_content_dialog_complete(&a,e.token,true));
    im_command_destroy(&cmd);
    return 0;
}
