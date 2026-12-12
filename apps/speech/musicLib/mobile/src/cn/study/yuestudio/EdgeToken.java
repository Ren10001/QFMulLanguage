/* Adapted from rany2/edge-tts 7.3.1 drm.py, LGPL-3.0.
 * https://github.com/rany2/edge-tts . Original Python source remains in musicLib/vendor/microsoft.
 * Uses ordinary SHA round loops in place of the upstream unrolled implementation.
 */
package cn.study.yuestudio;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.Locale;

final class EdgeToken {
    private static int s0(int x) { return Integer.rotateRight(x, 7) ^ Integer.rotateRight(x, 18) ^ (x >>> 3); }
    private static int s1(int x) { return Integer.rotateRight(x, 17) ^ Integer.rotateRight(x, 19) ^ (x >>> 10); }
    private static void expand(int[] w, int start) {
        for (int i = start; i < 64; i++) w[i] = s1(w[i-2]) + w[i-7] + s0(w[i-15]) + w[i-16];
    }
    private static int[] rounds(int[] state, int[] w, int start) {
        int a=state[0], b=state[1], c=state[2], d=state[3], e=state[4], f=state[5], g=state[6], h=state[7];
        for (int i=start; i<64; i++) {
            int k = start == 14 && i == 14 ? 0xc9dc06a7 : EdgeConstants.K[i];
            int t1 = h + (Integer.rotateRight(e,6) ^ Integer.rotateRight(e,11) ^ Integer.rotateRight(e,25))
                + (g ^ (e & (f ^ g))) + k + w[i];
            int t2 = (Integer.rotateRight(a,2) ^ Integer.rotateRight(a,13) ^ Integer.rotateRight(a,22))
                + ((a & b) | (c & (a | b)));
            h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
        }
        return new int[]{a,b,c,d,e,f,g,h};
    }
    private static byte[] digest(byte[] data) {
        int[] w = new int[64];
        w[14] = ((data[0]&255)<<16) | ((data[1]&255)<<8) | (data[2]&255);
        w[15] = ByteBuffer.wrap(data,3,4).getInt();
        for (int i=16; i<30; i++) {
            int value=EdgeConstants.SCHEDULE[i-16];
            if (i-2>=14) value+=s1(w[i-2]) ^ (i==16 ? 0x000b92c0 : 0);
            if (i-7>=14) value+=w[i-7];
            if (i-15>=14) value+=s0(w[i-15]) ^ (i==29 ? 0x059c0b80 : 0);
            w[i]=value;
        }
        w[30]=s1(w[28])+w[23]+s0(w[15])+w[14]+0xc9dc06a7-EdgeConstants.K[14];
        expand(w,31);
        int[] initial=rounds(EdgeConstants.STATE,w,14), state=new int[8];
        for (int i=0;i<8;i++) state[i]=EdgeConstants.INITIAL[i]+initial[i];
        int length=57+data.length;
        int zeros=(55-length)%64;
        if (zeros<0) zeros+=64;
        ByteBuffer padded=ByteBuffer.allocate(data.length-7+1+zeros+8);
        padded.put(data,7,data.length-7).put((byte)128).put(new byte[zeros]).putLong((long)length*8);
        padded.flip();
        while (padded.remaining()>0) {
            for(int i=0;i<16;i++) w[i]=padded.getInt();
            expand(w,16);
            int[] part=rounds(state,w,0);
            for(int i=0;i<8;i++) state[i]+=part[i];
        }
        ByteBuffer output=ByteBuffer.allocate(32);
        for(int x:state) output.putInt(x);
        return output.array();
    }
    private static int rol(int x) { return Integer.rotateLeft(x,16); }
    private static byte[] cs(byte[] data, byte[] digest) {
        ByteBuffer keys=ByteBuffer.wrap(digest).order(ByteOrder.LITTLE_ENDIAN);
        int ka=keys.getInt()|1, kb=keys.getInt()|1;
        int[] factors={ka*0x82893933,kb*0x82893933};
        int words=((data.length+1+3)/4+1)/2*2;
        int[] terms=new int[EdgeConstants.CS.length+words], offsets=new int[terms.length];
        for(int i=0;i<EdgeConstants.CS.length;i++) {
            terms[i]=EdgeConstants.CS[i][0]*factors[i%2]; offsets[i]=EdgeConstants.CS[i][1];
        }
        ByteBuffer padded=ByteBuffer.allocate(words*4).order(ByteOrder.LITTLE_ENDIAN);
        padded.put((byte)0).put(data).rewind();
        for(int i=0;i<words;i++) {
            int word=padded.getInt(), j=EdgeConstants.CS.length+i;
            terms[j]=word*(i%2==0?ka:kb);
            offsets[j]=rol(word)*(i%2==0?0xef0569fb:0xc31713db);
            if(i==0) { terms[j]+=0xf2f90b1a*factors[0]; offsets[j]+=0x0b1a0000; }
        }
        int swapAcc=0, swapLast=0, state=0, acc=0;
        for(int i=0;i<terms.length;i+=2) {
            int x=terms[i],y=terms[i+1];
            int q=rol(offsets[i]+x)*0x76f50f34;
            swapAcc+=rol(q)*0xc3efea97+q;
            q=rol(offsets[i+1]+y)*0x1881ce3c;
            swapLast=rol(q)*0x35bd1ec9+q; swapAcc+=swapLast;
            state=state*ka+x;
            state=rol(state)*0xcf98b111; state=rol(state)*0x87085b9f;
            state=rol(state)*0x12ceb96d; state=rol(state)*0x257e1d83;
            acc+=state;
            int t=state*kb+y;
            t=rol(t)*0xa27416f5; t=rol(t)*0xd38396ff;
            state=rol(rol(t)*0x7c932b89)*0xbfa49f69; acc+=state;
        }
        return ByteBuffer.allocate(8).order(ByteOrder.LITTLE_ENDIAN).putInt(swapLast^state).putInt(swapAcc^acc).array();
    }
    static String hex(byte[] data) {
        StringBuilder text=new StringBuilder();
        for(byte b:data) text.append(String.format(Locale.ROOT,"%02X", b&255));
        return text.toString();
    }
    static String token(long unixSeconds) {
        long seconds=unixSeconds+11644473600L;
        long ticks=(seconds-seconds%300)*10000000L;
        byte[] data=(Long.toString(ticks)+EdgeConstants.TOKEN).getBytes(StandardCharsets.US_ASCII);
        byte[] digest=digest(data);
        return hex(cs(data,digest))+"-"+hex(digest);
    }
}
