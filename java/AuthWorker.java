package org.flowprobe;
// JVM test double only. The APK uses the actual Android AuthWorker.
public class AuthWorker {
    byte[] stored;
    public byte[] pin() {return stored;}
    public void remember(byte[] value){stored=value.clone();}
    String last = "";
    public void report(String message, int finished) { last = message; }
}
