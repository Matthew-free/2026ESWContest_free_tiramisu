#define _USE_MATH_DEFINES
#include <stdio.h>
#include <stdlib.h>
#include "../firmware/baby_cry_firmware/cry_model.h"
int main(int c,char**v){ FILE*f=fopen(v[1],"rb"); int16_t buf[CM_N]; int k=0;
  while(fread(buf,2,CM_N,f)==CM_N){ cm_push_frame(buf); if(++k==CM_NF) break; }
  printf("%.6f\n", cm_cry_prob()); return 0; }
