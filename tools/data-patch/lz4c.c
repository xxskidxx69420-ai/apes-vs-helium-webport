// Minimal LZ4 block compressor/decompressor.
// usage: lz4c c <in> <out> <blocksize>  -> out = concatenated compressed blocks, sizes written to <out>.sizes (u32 usize,u32 csize per block)
//        lz4c d <in> <usize> <out>        -> decompress one block
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#define HBITS 16
static uint32_t rd32(const uint8_t*p){uint32_t v;memcpy(&v,p,4);return v;}
static int compress_block(const uint8_t*src,int n,uint8_t*dst){
  static int32_t ht[1<<HBITS];
  for(int i=0;i<(1<<HBITS);i++)ht[i]=-100000;
  int ip=0,anchor=0,op=0;
  int mflimit=n-12, last_literals=n-5;
  while(ip<mflimit){
    uint32_t seq=rd32(src+ip); uint32_t h=(seq*2654435761u)>>(32-HBITS);
    int ref=ht[h]; ht[h]=ip;
    if(ref<0||ip-ref>65535||rd32(src+ref)!=seq){ip++;continue;}
    // extend backwards
    while(ip>anchor&&ref>0&&src[ip-1]==src[ref-1]){ip--;ref--;}
    int ml=4; while(ip+ml<last_literals&&src[ip+ml]==src[ref+ml])ml++;
    int ll=ip-anchor;
    uint8_t*tok=dst+op++;
    int t=(ll>=15?15:ll)<<4;
    if(ll>=15){int r=ll-15;while(r>=255){dst[op++]=255;r-=255;}dst[op++]=r;}
    memcpy(dst+op,src+anchor,ll);op+=ll;
    int off=ip-ref;dst[op++]=off&255;dst[op++]=off>>8;
    int m=ml-4; t|=(m>=15?15:m);
    if(m>=15){int r=m-15;while(r>=255){dst[op++]=255;r-=255;}dst[op++]=r;}
    *tok=t;
    for(int k=ip+1;k<ip+ml&&k<mflimit;k+=2){uint32_t s2=rd32(src+k);ht[(s2*2654435761u)>>(32-HBITS)]=k;}
    ip+=ml;anchor=ip;
  }
  int ll=n-anchor; uint8_t*tok=dst+op++;
  *tok=(ll>=15?15:ll)<<4;
  if(ll>=15){int r=ll-15;while(r>=255){dst[op++]=255;r-=255;}dst[op++]=r;}
  memcpy(dst+op,src+anchor,ll);op+=ll;
  return op;
}
static int decompress_block(const uint8_t*src,int n,uint8_t*dst,int cap){
  int ip=0,op=0;
  while(ip<n){
    int t=src[ip++]; int ll=t>>4;
    if(ll==15){int b;do{b=src[ip++];ll+=b;}while(b==255);}
    if(op+ll>cap)return -1;
    memcpy(dst+op,src+ip,ll);ip+=ll;op+=ll;
    if(ip>=n)break;
    int off=src[ip]|(src[ip+1]<<8);ip+=2;
    int ml=t&15; if(ml==15){int b;do{b=src[ip++];ml+=b;}while(b==255);} ml+=4;
    if(off==0||off>op||op+ml>cap)return -2;
    for(int k=0;k<ml;k++){dst[op]=dst[op-off];op++;}
  }
  return op;
}
int main(int argc,char**argv){
  if(argv[1][0]=='c'){
    FILE*f=fopen(argv[2],"rb");fseek(f,0,SEEK_END);long n=ftell(f);fseek(f,0,SEEK_SET);
    uint8_t*in=malloc(n);fread(in,1,n,f);fclose(f);
    int bs=atoi(argv[4]); uint8_t*out=malloc(bs+bs/255+64); uint8_t*chk=malloc(bs);
    FILE*o=fopen(argv[3],"wb"); char sn[4096];snprintf(sn,sizeof sn,"%s.sizes",argv[3]);FILE*s=fopen(sn,"wb");
    for(long p=0;p<n;p+=bs){int len=(n-p<bs)?(int)(n-p):bs;
      int c=compress_block(in+p,len,out);
      int dd=decompress_block(out,c,chk,bs);
      if(dd!=len||memcmp(chk,in+p,len)){fprintf(stderr,"verify fail at %ld\n",p);return 1;}
      uint32_t sz[2]={len,c};fwrite(sz,4,2,s);fwrite(out,1,c,o);}
    fclose(o);fclose(s);return 0;
  } else {
    FILE*f=fopen(argv[2],"rb");fseek(f,0,SEEK_END);long n=ftell(f);fseek(f,0,SEEK_SET);
    uint8_t*in=malloc(n);fread(in,1,n,f);fclose(f);int cap=atoi(argv[3]);uint8_t*out=malloc(cap);
    int r=decompress_block(in,n,out,cap);if(r<0){fprintf(stderr,"err %d\n",r);return 1;}
    FILE*o=fopen(argv[4],"wb");fwrite(out,1,r,o);fclose(o);return 0;
  }
}
