/* No C library initialization or allocator on this target. */
#include <stddef.h>
void *memset(void *dest,int x,size_t n){
    unsigned char *d=dest;
    while(n--)*d++=(unsigned char)x;
    return dest;
}
