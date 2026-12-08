# Crafted media cover: Root code execution in the EntryNav2 lab

As of December 8, 2026, this research concerns an owner-controlled BMW/MINI head unit and an isolated QEMU copy of EntryNav2 software `SWFL 00003BB8 / 002.176.001`. Root code execution has not been demonstrated in the vehicle.

## Observation

A specially crafted PNG embedded as MP3 cover art reached the original HMI image decoder through the normal USB media path. In one lab series, the tested variant executed root code in five of seven runs; in two runs, the HMI crashed without root code execution. This ratio is not an estimate of success in a vehicle.

Two additional fresh QEMU boots combined the normal media path with the original SSH and firewall configuration. Both runs showed root code execution, followed by a temporary TCP/22 firewall exception and a successful root SSH login over an entirely virtual network. The HMI was then restarted manually. A separate boot using the production systemd configuration confirmed that the original SSH socket accepted a root login after the firewall exception. These two setups were not combined in a single run.

## Lab-specific changes

The guest uses a replacement kernel and shims for missing QEMU devices and graphics functions. In the normal USB-path runs, the original media processes and SSH service were started manually. The HMI did not have a decoder or allocation probe loaded. Memory layout, timing, and boot behavior may differ on a vehicle head unit.

The separate [EntryEvo Shell Lab](https://github.com/elsi06/entryevo-shell-lab) contains a QEMU base-shell helper and offline ECU experiments. That repository does not contain the cover-art experiments or their artifacts. The finding itself **was reproduced multiple times** in a different isolated QEMU setup, as detailed above.

## Vehicle observation

During a test on the owner-controlled vehicle, the cover art and later a generic USB icon appeared. After a head-unit restart, TCP/22 checks timed out. This neither proves nor rules out a temporary success before the restart. A reliable recovery path after an HMI crash has not been confirmed on the vehicle.

## Open research questions

- Under what conditions does a stock head unit decode the cover, and how does its memory layout differ from the lab?
- How reliably does the observed root code execution reproduce across software versions and boots?
- How does the production ResetManager respond to an HMI crash?
- Which measurements can be made read-only, without changing coding or firmware?

This public repository contains no crafted cover files, payload generators, proprietary firmware, passwords, or vehicle identifiers. The report supports independent assessment of the lab evidence and is not a procedure for use on a vehicle.
