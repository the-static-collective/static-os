package org.abundent.staticmobile;
import java.util.Locale;
final class HumanIntent {
 enum Move { ORIENT, DISCOVER, LISTEN, FILES, GRO, RECEIVE_TEST, HUMAN_GATES, EVIDENCE, UNKNOWN }
 // Port of Full Measure's explicit normalization and bounded intent approach, not an LLM or shell.
 static Move interpret(String input){
 String s=input.trim().toLowerCase(Locale.ROOT).replaceAll("[?!.,]+$","").replaceAll("\\s+"," ");
 switch(s){
 case "where am i":case "orient":case "orient me":return Move.ORIENT;
 case "what can i do":case "what can i safely do":case "what doors are nearby":case "nearby doors":case "show doors":case "discover":return Move.DISCOVER;
 case "listen":case "music":case "radio":case "humkin":case "open humkin":case "listen to music":return Move.LISTEN;
 case "files":case "fileport":case "open fileport":return Move.FILES;
 case "gro":case "open gro":return Move.GRO;
 case "receive test organ":case "install test organ":case "receive probe":return Move.RECEIVE_TEST;
 case "what needs me":case "human gates":case "what needs a human":return Move.HUMAN_GATES;
 case "evidence":case "show evidence":case "show me the evidence":case "workshop":return Move.EVIDENCE;
 default:return Move.UNKNOWN;
 }
 }
}
