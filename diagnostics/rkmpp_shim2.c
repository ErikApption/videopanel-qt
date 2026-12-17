/* rkmpp_shim.c — gcc -shared -fPIC -O2 -o /tmp/rkmpp_shim.so rkmpp_shim.c -ldl */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdio.h>

typedef struct AVCodec AVCodec;
static const AVCodec *(*real_find)(int);
static const AVCodec *(*real_by_name)(const char *);
static int (*real_open2)(void *, const AVCodec *, void **);

static const char *cname(const AVCodec *c) { return c ? *(const char *const *)c : "(null)"; }

static const char *pick(int id) {
    switch (id) {
    case 226: return "av1_rkmpp";
    case 27:  return "h264_rkmpp";
    case 173: return "hevc_rkmpp";
    case 167: return "vp9_rkmpp";
    default:  return NULL;
    }
}

__attribute__((constructor))
static void init(void) {
    void *h = dlopen("libavcodec.so.61", RTLD_NOW | RTLD_GLOBAL);
    if (!h) h = dlopen("libavcodec.so.62", RTLD_NOW | RTLD_GLOBAL);
    if (h) {
        real_find    = dlsym(h, "avcodec_find_decoder");
        real_by_name = dlsym(h, "avcodec_find_decoder_by_name");
        real_open2   = dlsym(h, "avcodec_open2");
    }
    if (!real_open2) real_open2 = dlsym(RTLD_NEXT, "avcodec_open2");
    fprintf(stderr, "[shim] init find=%p by_name=%p open2=%p\n",
            (void *)real_find, (void *)real_by_name, (void *)real_open2);
}

const AVCodec *avcodec_find_decoder(int id) {
    const char *n = pick(id);
    const AVCodec *c = (n && real_by_name) ? real_by_name(n) : NULL;
    if (!c) c = real_find ? real_find(id) : NULL;
    fprintf(stderr, "[shim] find id=%d -> %s\n", id, cname(c));
    return c;
}

int avcodec_open2(void *ctx, const AVCodec *codec, void **opts) {
    int r = real_open2 ? real_open2(ctx, codec, opts) : -1;
    fprintf(stderr, "[shim] open2 %-14s -> %d\n", cname(codec), r);
    return r;
}

