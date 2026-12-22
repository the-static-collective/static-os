# Weave 001: a translation bench in Static OS

A plain-text reader can show the nine lines of *Three Knocks*, but not which
lines the author assigned to voice, place, and invitation. Two different
authored role assignments produce exactly the same plain text in the test.
Weave emits that target text plus a small companion for title and roles, says
what the target leaves out, and reconstructs the named readings on return.
It reconstructs canonical Weave, not arbitrary whitespace in a source file.
Only explicit authored roles are carried. An unlabelled poem is not evidence
of an intentional weave or a recoverable lost reading.

## Use it locally

```sh
python scripts/static-weave.py plain fixtures/weave-001/three-knocks.weave
python scripts/static-weave.py pack fixtures/weave-001/three-knocks.weave \
  | python scripts/static-weave.py restore -
python weave/broadside.py inspect path/to/plain.txt --stride 3
python weave/foundry.py fixtures/weave-001/handoff.spec.json /tmp/handoff.py
python /tmp/handoff.py fixtures/weave-001/holiday-hours.handoff
```

Weave and Foundry are sibling tools on a regular Python Static OS checkout;
they don't need Node or network. This slice isn't added to a boot image or
a workstation UI. The packet checks the plain-text digest as a functional
binding, not as proof of authorship. Edit application is not implemented:
a changed projection fails rather than silently discarding or rewriting roles.

## Run the reLATTE proof

Use Node 24, standard npm dependencies, and an unchanged reLATTE checkout
at `d2f18b0a26d177c76ebfe45edcf93aa60c10fd49`. With the dependency already
installed, the trial itself is offline:

```sh
python scripts/static-weave-relatte.py /path/to/prepared/reLATTE
```

The trial uses reLATTE's existing opaque round trip and material-delivery
entrypoints. It sends the exact packet bytes to a **separate local receiver
process**, verifies HOLD/custody, and runs a fresh Static OS process against
only the bytes retained by the receiver. [Recorded receipt](../fixtures/weave-001/relatte-receipt.json).
The local run used a Node build of the unmodified upstream v3.0.1
`json-canonicalize` release source because the npm registry was unavailable
on that machine. CI prepares the normal registry dependency. The proof is
POSIX/local file transport only. No remote delivery, custody outside the
temporary directory, admission, execution, publishing, or claim of identity.

## Read next

- Robert Nystrom's [*Crafting Interpreters*, “Representing Code”](https://github.com/munificent/craftinginterpreters/blob/master/book/representing-code.md):
  choose an intermediate representation both sides can use. I fed a short
  excerpt through Book Study and retained the [native MOTIF lesson receipt](../fixtures/weave-001/book-study-receipt.json).
- Matthew Butterick's [*Beautiful Racket*, “Packaging our language”](https://beautifulracket.com/bf/packaging-our-language.html):
  the same authored language should move from a local example into an explicit
  package without rewriting the reader. Applied here as importable modules and
  a CLI, not a Racket package.
- Foster et al., [“Combinators for Bi-Directional Tree Transformations”](https://www.cs.cornell.edu/~jnfoster/papers/lenses.pdf):
  the next concrete test is a plain-view edit returned to source with untouched
  roles preserved, or an explicit refusal when a line insertion makes the
  mapping ambiguous. The current unchanged round trip is not a full lens.
