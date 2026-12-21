#include "rc15.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static void seal(uint8_t *f){
    unsigned a=0,b=0;
    for(int i=2;i<98;i++){ a+=f[i];b+=a; }
    f[98]=(uint8_t)a;f[99]=(uint8_t)b;
}
int main(void){
    uint8_t f[100]={181,98,1,7,92,0,100};
    uint32_t t,a;uint16_t v;
    f[26]=3; f[27]=1; f[66]=57;f[67]=48;f[74]=80;seal(f);
    assert(rc_pvt(f,100,&t,&a,&v)==1 && v==1235 && t==100 && a==80);
    assert(rc_pvt(f,99,&t,&a,&v)==-1 && v==RC_GAP);
    f[26]=0;assert(rc_pvt(f,100,&t,&a,&v)==-1);
    seal(f);assert(rc_pvt(f,100,&t,&a,&v)==0 && v==RC_GAP);
    f[26]=3;f[69]=255;seal(f);assert(rc_pvt(f,100,&t,&a,&v)==0);
    char line[100];
    for(int i=0;i<2;i++){
        sprintf(line,"$GNRMC,110000,%c,,,,,9.0,0.0,010126,,,A",i?'V':'A');
        unsigned sum=0;for(int j=1;line[j];j++)sum^=line[j];
        sprintf(line+strlen(line),"*%02X\r\n",sum);
        assert(rc_rmc(line,&v)==1-i && v==(i?RC_GAP:463));
    }
    line[8]='2'; assert(rc_rmc(line,&v)==-1);
    uint16_t z[]={65534,65534,RC_GAP,100,200,300,400,500,600};
    assert(rc_best5(z,7)==RC_GAP && rc_best5(z,9)==400);
    char buf[21];rc_csv(buf,25,RC_GAP);assert(!strcmp(buf,"25,\n"));
    rc_csv(buf,UINT32_MAX,65534);assert(!strcmp(buf,"4294967295,65534\n"));
    puts("PASS   C11 host tests | synthetic PVT and RMC, invalid frames, gap-aware best five, CSV");
}
