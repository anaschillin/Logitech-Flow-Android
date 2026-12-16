import java.util.Base64;
import java.nio.file.*;
import jdk.internal.org.objectweb.asm.*;
import jdk.internal.org.objectweb.asm.tree.*;
import jdk.internal.org.objectweb.asm.tree.analysis.*;
import jdk.internal.org.objectweb.asm.util.Printer;

// JDK 21 build helper. Only read the source class compiled in our own temp directory.
public class ReadClass {
    public static void main(String[] args) throws Exception {
        ClassNode c = new ClassNode();
        new ClassReader(Files.readAllBytes(Paths.get(args[0]))).accept(c, ClassReader.SKIP_DEBUG);
        System.out.println("CLASS "+c.name+" "+c.superName);
        for (FieldNode f: c.fields) {
            if ((f.access & Opcodes.ACC_STATIC) != 0) {
                if (f.value==null) throw new AssertionError(f.name);
                continue;
            }
            System.out.println("FIELD "+f.name+" "+f.desc);
        }
        for (MethodNode m: c.methods) {
            if ((m.access & Opcodes.ACC_STATIC) != 0) throw new AssertionError(m.name);
            System.out.println("METHOD "+m.name+" "+m.desc+" "+m.maxLocals+" "+m.maxStack);
            Frame<BasicValue>[] frames = new Analyzer<>(new BasicInterpreter()).analyze(c.name,m);
            InsnList nodes=m.instructions;
            for (TryCatchBlockNode t: m.tryCatchBlocks)
                System.out.println("CATCH "+nodes.indexOf(t.start)+" "+nodes.indexOf(t.end)+" "+nodes.indexOf(t.handler)+" "+t.type);
            for (int i=0; i<nodes.size(); ++i) {
                AbstractInsnNode n=nodes.get(i);
                Frame<BasicValue> f=frames[i];
                if (n instanceof LabelNode) { System.out.println("LABEL "+i);continue; }
                if (n.getOpcode()<0) continue;
                String op=Printer.OPCODES[n.getOpcode()];
                int d=0;
                for (int j=0; j<f.getStackSize(); ++j) d+=f.getStack(j).getSize();
                String tail="";
                if(n instanceof VarInsnNode v) tail=""+v.var;
                else if(n instanceof IincInsnNode v) tail=v.var+" "+v.incr;
                else if(n instanceof IntInsnNode v) tail=""+v.operand;
                else if(n instanceof TypeInsnNode v) tail=v.desc;
                else if(n instanceof FieldInsnNode v) tail=v.owner+" "+v.name+" "+v.desc;
                else if(n instanceof MethodInsnNode v) tail=v.owner+" "+v.name+" "+v.desc;
                else if(n instanceof JumpInsnNode v) tail=""+nodes.indexOf(v.label);
                else if(n instanceof LdcInsnNode v) {
                    if(v.cst instanceof String s) tail="S x"+Base64.getEncoder().encodeToString(s.getBytes("UTF-8"));
                    else if(v.cst instanceof Integer) tail="I "+v.cst;
                    else if(v.cst instanceof Long) tail="J "+v.cst;
                    else throw new AssertionError(v.cst);
                } else if(n.getOpcode()==Opcodes.DUP) tail=f.getStack(f.getStackSize()-1).isReference()?"A":"I";
                System.out.println("OP "+d+" "+op+" "+tail);
            }
        }
    }
}
