#include "rc15.h"
#include <string.h>
#include <stdio.h>
static uint32_t le(const uint8_t *p){
    return p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);
}
int rc_pvt(const uint8_t *f,size_t len,uint32_t *tow,uint32_t *acc,uint16_t *cms){
    *cms=RC_GAP;
    if(len!=100 || memcmp(f,"\xb5\x62\x01\x07\x5c\x00",6)) return -1;
    uint8_t a=0,b=0;
    for(int i=2;i<98;i++){ a+=f[i]; b+=a; }
    if(f[98]!=a || f[99]!=b) return -1;
    const uint8_t *p=f+6;
    *tow=le(p); *acc=le(p+68);
    uint32_t mm=le(p+60); /* signed negatives also exceed this range */
    if((p[20]!=2 && p[20]!=3) || !(p[21]&1) || mm>655344) return 0;
    *cms=(uint16_t)((mm+5)/10);
    return 1;
}
static int hexval(char c){
    if(c>='0' && c<='9') return c-'0';
    if(c>='a' && c<='f') return c-'a'+10;
    if(c>='A' && c<='F') return c-'A'+10;
    return -1;
}
int rc_rmc(const char *s,uint16_t *cms){
    *cms=RC_GAP;
    if(strncmp(s,"$GPRMC,",7) && strncmp(s,"$GNRMC,",7)) return -1;
    uint8_t sum=0;
    const char *end=strchr(s,'*');
    if(!end || !end[1] || !end[2] || (end[3] && strcmp(end+3,"\n") &&
            strcmp(end+3,"\r\n") && strcmp(end+3,"\r"))) return -1;
    for(const char *p=s+1;p<end;p++) sum^=(uint8_t)*p;
    if(hexval(end[1])!=(sum>>4) || hexval(end[2])!=(sum&15)) return -1;
    const char *field=s+1;
    for(int i=0;i<7;i++){
        const char *comma=memchr(field,',',(size_t)(end-field));
        if(!comma) return -1;
        if(i==2 && (comma-field!=1 || *field!='A')) return 0;
        field=comma+1;
    }
    if(field==end || *field==',') return 0;
    uint32_t num=0,scale=1;
    int dot=0,digits=0;
    for(;field<end && *field!=',';field++){
        if(*field=='.' && !dot){ dot=1; continue; }
        if(*field<'0'||*field>'9'||++digits>9) return -1;
        num=num*10+(*field-'0');
        if(dot) scale*=10;
    }
    if(!digits || field==end) return -1;
    uint64_t denom=9ULL*scale;
    uint64_t v=(463ULL*num+denom/2)/denom;
    if(v>=RC_GAP) return 0;
    *cms=(uint16_t)v;
    return 1;
}
uint16_t rc_best5(const uint16_t *x,size_t n){
    uint32_t total=0; size_t streak=0;
    uint16_t best=RC_GAP;
    for(size_t i=0;i<n;i++){
        if(x[i]==RC_GAP){streak=0;total=0;continue;}
        total+=x[i];
        if(++streak>5) total-=x[i-5];
        if(streak>=5 && (best==RC_GAP || (total+2)/5>best)) best=(total+2)/5;
    }
    return best;
}
int rc_csv(char out[21],uint32_t i,uint16_t v){
    if(v==RC_GAP) return snprintf(out,21,"%lu,\n",(unsigned long)i);
    return snprintf(out,21,"%lu,%u\n",(unsigned long)i,(unsigned)v);
}
