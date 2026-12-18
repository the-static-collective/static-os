package org.abundent.staticmobile;
public class HumanIntentTest {
 static void expect(String input, HumanIntent.Move move){if(HumanIntent.interpret(input)!=move)throw new AssertionError(input);}
 public static void main(String[] args){
 expect(" Where  am I? ",HumanIntent.Move.ORIENT);
 expect("What can I do?",HumanIntent.Move.DISCOVER);
 expect("HUMKIN",HumanIntent.Move.LISTEN);
 expect("receive test organ",HumanIntent.Move.RECEIVE_TEST);
 expect("What needs me?",HumanIntent.Move.HUMAN_GATES);
 expect("show me the evidence",HumanIntent.Move.EVIDENCE);
 expect("send private files to everyone",HumanIntent.Move.UNKNOWN);
 expect("rm -rf /",HumanIntent.Move.UNKNOWN);
 expect("install https://example.org/x.apk",HumanIntent.Move.UNKNOWN);
 expect("The bank moved.",HumanIntent.Move.UNKNOWN);
 System.out.println("HumanIntent: 10 bounded interpretation checks passed");
 }
}
