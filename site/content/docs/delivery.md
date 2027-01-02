# Delivery

Every action says what is known about its effect. Read that before you do anything else.

## The three answers

| `delivery` | What is known | What to do |
|---|---|---|
| `not_delivered` | The app received nothing | Fix the cause and try again |
| `delivered_unverified` | The app accepted it. The effect is not known | Look at the app |
| A verified step | FerroDesktop saw the change itself | Go on |

Next to it, `retry` is `safe` or `unsafe`.

## Why a press is unverified

A button can mean anything. Only the app knows whether an order was sent or a file was saved. FerroDesktop reports that the press was accepted, and you check the result: a new title, a message, a changed value.

Some changes have only one meaning. Ticking a box, filling in a field, and scrolling something into view are read back, and the step says `"verified": true`.

## The rule for agents

1. Act once.
2. Look again with `find`, `get` or `wait`.
3. Repeat only if `retry` is `safe`, or if you have seen that nothing changed.

Pressing “Send” twice because the first reply was unclear is the mistake this prevents.
