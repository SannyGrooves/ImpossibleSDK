#include "controls/menu.h"
#include <stdio.h>
#include <stdlib.h>

#define D(n) ((n)*IM_ONE)
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"check %d: %s\n",__LINE__,#x); return 1; } } while (0)
static void *allocate(void *ctx, size_t size) { (void)ctx; return malloc(size); }
static void *resize(void *ctx, void *p, size_t old, size_t size) { (void)ctx; (void)old; return realloc(p,size); }
static void release(void *ctx, void *p, size_t size) { (void)ctx; (void)size; free(p); }

static size_t invoked, expanded;
static bool handle(im_menu *menu, im_menu_action action, size_t index, void *ctx) {
    (void)ctx;
    if (action == IM_MENU_EXPAND) expanded = index+1;
    if (action == IM_MENU_EXECUTE) invoked = index+1;
    if (action == IM_MENU_DISMISS) im_menu_close(menu);
    return true;
}

int main(int argc, char **argv) {
    CHECK(argc == 2);
    FILE *file = fopen(argv[1],"rb");
    CHECK(file && !fseek(file,0,SEEK_END));
    long bytes = ftell(file);
    CHECK(bytes > 0 && !fseek(file,0,SEEK_SET));
    unsigned char *data = malloc((size_t)bytes);
    CHECK(data && fread(data,1,(size_t)bytes,file)==(size_t)bytes);
    fclose(file);
    im_font font;
    CHECK(im_font_init(&font,data,(size_t)bytes));
    im_menu_item child = {.label="Child"};
    im_menu_item items[] = {
        {.label="Open",.access_key='O',.hint="Ctrl+O",.icon=IM_ICON_CALCULATOR},
        {.label="Checked",.kind=IM_MENU_TOGGLE,.checked=true},
        {.label="More",.kind=IM_MENU_SPLIT,.children=&child,.count=1},
        {.kind=IM_MENU_SEPARATOR},
        {.label="Quit",.hint="Alt+F4"}
    };
    im_menu_options o = {.alloc={allocate,resize,release,NULL},.font=&font,
        .max_width=D(600),.max_height=D(120),.text_scale=100,.palette={.theme=IM_LIGHT}};
    im_menu_layout l;
    im_menu_row rows[5];
    CHECK(im_menu_measure(&o,items,5,&l,rows));
    CHECK(l.height==D(120) && l.extent>l.height && l.width<=D(600));
    CHECK(rows[0].label.left==rows[1].label.left && rows[1].label.left==rows[2].label.left);
    CHECK(rows[0].hint.left==rows[4].hint.left && rows[0].icon.left>rows[1].check.left);
    CHECK(rows[2].secondary.left==rows[2].primary.right && rows[2].secondary.right==rows[2].bounds.right);
    im_fixed left=rows[0].label.left, width=l.width, height=rows[0].bounds.bottom-rows[0].bounds.top;
    o.rtl=true;
    CHECK(im_menu_measure(&o,items,5,&l,rows));
    CHECK(rows[0].label.right==width-left && rows[2].primary.left==rows[2].secondary.right);
    o.touch=true;
    CHECK(im_menu_measure(&o,items,5,&l,rows));
    CHECK(rows[2].secondary.right-rows[2].secondary.left>=D(40));
    CHECK(rows[2].bounds.bottom-rows[2].bounds.top>=D(40) && rows[0].bounds.bottom-rows[0].bounds.top>height);
    o.text_scale=300;
    CHECK(im_menu_measure(&o,items,5,&l,rows) && l.width>width);
    im_menu menu={0};
    items[1].disabled=true;
    o.rtl=false; o.touch=false; o.text_scale=100;
    CHECK(im_menu_show(&menu,&o,items,5,rows,handle,NULL));
    CHECK(menu.focus==0);
    im_input_event key={.kind=IM_INPUT_KEY_DOWN,.key=IM_VK_DOWN};
    CHECK(im_menu_input(&menu,&key,IM_ONE) && menu.focus==2);
    key.key=IM_VK_RIGHT;
    CHECK(im_menu_input(&menu,&key,IM_ONE) && expanded==3 && !invoked);
    key.key=IM_VK_RETURN;
    CHECK(im_menu_input(&menu,&key,IM_ONE) && invoked==3);
    key.key=0x23;
    CHECK(im_menu_input(&menu,&key,IM_ONE) && menu.focus==4 && menu.offset>0);
    key.key=IM_VK_DOWN;
    CHECK(im_menu_input(&menu,&key,IM_ONE) && menu.focus==0 && menu.offset==0);
    CHECK(!im_menu_activate(&menu,1,false));
    im_input_event letter={.kind=IM_INPUT_TEXT,.codepoint='q'};
    CHECK(im_menu_input(&menu,&letter,IM_ONE) && menu.focus==4);
    items[0].label="Édition";
    letter.codepoint=0xe9;
    CHECK(im_menu_input(&menu,&letter,IM_ONE) && menu.focus==0);
    items[0].label="Open";
    key.key='O'; key.mods=IM_INPUT_MOD_ALT;
    CHECK(im_menu_input(&menu,&key,IM_ONE) && invoked==1);
    key.mods=0;
    expanded=0;
    im_input_event move={.kind=IM_INPUT_POINTER_MOVE,.device=IM_DEVICE_MOUSE,
        .dev_x=rows[2].secondary.left+D(3),.dev_y=rows[2].bounds.top+D(2),.timestamp_ms=100};
    CHECK(im_menu_input(&menu,&move,IM_ONE));
    uint64_t generation=menu.generation;
    CHECK(!im_menu_tick(&menu,generation,499) && !expanded);
    CHECK(im_menu_tick(&menu,generation,500) && expanded==3);
    im_menu_close(&menu);
    CHECK(im_menu_show(&menu,&o,items,5,rows,handle,NULL));
    CHECK(!im_menu_tick(&menu,generation,900));
    im_peer_tree tree;
    im_peer_id root;
    CHECK(im_peer_tree_init(&tree,o.alloc)==IM_PEER_OK);
    CHECK(im_menu_create_peer(&menu,&tree,IM_PEER_NONE,&root)==IM_PEER_OK);
    im_peer_info info;
    CHECK(im_peer_get_info(&tree,root,&info)==IM_PEER_OK && info.role==IM_ROLE_MENU && info.child_count==5);
    im_peer_id old=rows[2].peer;
    CHECK(im_peer_toggle(&tree,rows[1].peer)==IM_PEER_ERR_DISABLED);
    invoked=expanded=0;
    CHECK(im_peer_invoke(&tree,rows[0].peer)==IM_PEER_OK && invoked==1);
    CHECK(im_peer_expand(&tree,old)==IM_PEER_OK && expanded==3);
    CHECK(im_peer_collapse(&tree,old)==IM_PEER_OK && menu.expanded==SIZE_MAX);
    key.key=IM_VK_ESCAPE;
    CHECK(im_menu_input(&menu,&key,IM_ONE) && !menu.open);
    CHECK(!im_peer_is_alive(&tree,old) && im_peer_invoke(&tree,old)!=IM_PEER_OK);
    im_peer_tree_destroy(&tree);
    child=(im_menu_item){.label="Cycle",.kind=IM_MENU_SUBMENU,.children=items,.count=5};
    CHECK(!im_menu_measure(&o,items,5,&l,rows));
    child=(im_menu_item){.label="Bad\xff"};
    CHECK(!im_menu_measure(&o,items,5,&l,rows));
    free(data);
    return 0;
}
