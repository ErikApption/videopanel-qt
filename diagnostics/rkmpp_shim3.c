/* rkmpp_shim.c
   Compile: gcc -shared -fPIC -O2 -o /tmp/rkmpp_shim.so rkmpp_shim3.c -ldl
*/
#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdio.h>

typedef struct AVCodec AVCodec;

static const AVCodec *(*real_find)(int);
static const AVCodec *(*real_by_name)(const char *);
static int (*real_open2)(void *, const AVCodec *, void **);

static struct { int id; const AVCodec *codec; } rkmpp_map[16];
static int rkmpp_count = 0;

static const char *cname(const AVCodec *c) { return c ? *(const char *const *)c : "(null)"; }

__attribute__((constructor))
static void init(void) {
    void *h = dlopen("libavcodec.so.61", RTLD_NOW | RTLD_GLOBAL);
    if (!h) h = dlopen("libavcodec.so.62", RTLD_NOW | RTLD_GLOBAL);
    if (!h) return;

    real_find    = dlsym(h, "avcodec_find_decoder");
    real_by_name = dlsym(h, "avcodec_find_decoder_by_name");
    real_open2   = dlsym(h, "avcodec_open2");

    if (!real_by_name) return;

    const char *names[] = {"av1_rkmpp", "h264_rkmpp", "hevc_rkmpp", "vp9_rkmpp"};
    for (int i = 0; i < 4; i++) {
        const AVCodec *c = real_by_name(names[i]);
        if (c) {
            // type is at 16, id is at 20
            int type = *(int*)((char*)c + 16);
            int id   = *(int*)((char*)c + 20);
            rkmpp_map[rkmpp_count].id = id;
            rkmpp_map[rkmpp_count].codec = c;
            rkmpp_count++;
            fprintf(stderr, "[shim] mapped %s -> id %d (type=%d)\n", names[i], id, type);
        }
    }
}

const AVCodec *avcodec_find_decoder(int id) {
    for (int i = 0; i < rkmpp_count; i++) {
        if (rkmpp_map[i].id == id) {
            fprintf(stderr, "[shim] find id=%d -> %s (rkmpp)\n", id, cname(rkmpp_map[i].codec));
            return rkmpp_map[i].codec;
        }
    }
    const AVCodec *c = real_find ? real_find(id) : NULL;
    if (id > 0 && id < 300) {
        fprintf(stderr, "[shim] find id=%d -> %s (default)\n", id, cname(c));
    }
    return c;
}

