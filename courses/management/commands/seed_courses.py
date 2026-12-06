from django.core.management.base import BaseCommand
from django.db import transaction

from courses.models import Course, Module, Lesson


def text(*paragraphs):
    return "\n\n".join(paragraphs)


COURSES = [
    {
        "title": "Neuroanatomy Basics",
        "description": "A beginner-friendly tour of the brain and spinal cord: major structures, lobes, protective layers and blood supply.",
        "category": "Neuroanatomy",
        "level": "Beginner",
        "modules": [
            {
                "title": "The Central Nervous System",
                "description": "The big picture of the brain and spinal cord.",
                "lessons": [
                    {
                        "title": "Overview of the Brain",
                        "description": "The three major parts of the brain and what each one does.",
                        "content": text(
                            "The adult human brain weighs about 1.3 to 1.4 kg and has three major parts: the cerebrum, the cerebellum and the brainstem.",
                            "The cerebrum is the largest part. It is divided into two hemispheres joined by the corpus callosum. Its outer layer, the cerebral cortex, handles conscious thought, sensation, movement and language.",
                            "The cerebellum sits below the occipital lobes and behind the brainstem. It coordinates movement, balance and posture, and helps refine learned motor skills.",
                            "The brainstem links the brain to the spinal cord. Its three parts are the midbrain, pons and medulla oblongata, and it controls vital functions such as breathing, heart rate and consciousness.",
                            "Key idea: the cerebrum decides, the cerebellum refines, and the brainstem keeps you alive.",
                        ),
                    },
                    {
                        "title": "The Spinal Cord",
                        "description": "Structure of the spinal cord and how it connects to the body.",
                        "content": text(
                            "The adult spinal cord is about 42 to 45 cm long. It runs from the medulla at the foramen magnum down to roughly the L1-L2 vertebral level, where it ends as the conus medullaris.",
                            "It gives rise to 31 pairs of spinal nerves: 8 cervical, 12 thoracic, 5 lumbar, 5 sacral and 1 coccygeal.",
                            "In cross-section, grey matter forms a butterfly shape in the centre and contains neuron cell bodies. The surrounding white matter holds ascending (sensory) and descending (motor) tracts.",
                            "Dorsal roots carry sensory information into the cord, and ventral roots carry motor signals out. Below the conus medullaris, a bundle of nerve roots called the cauda equina continues down the spinal canal.",
                        ),
                    },
                ],
            },
            {
                "title": "Brain Regions and Lobes",
                "description": "Cortical lobes and the deep structures beneath them.",
                "lessons": [
                    {
                        "title": "The Four Lobes",
                        "description": "Frontal, parietal, temporal and occipital lobes and their main roles.",
                        "content": text(
                            "Each cerebral hemisphere is divided into four lobes.",
                            "Frontal lobe: planning, decision making, voluntary movement (primary motor cortex) and, in the dominant hemisphere, speech production (Broca's area).",
                            "Parietal lobe: touch, body position and spatial awareness (primary somatosensory cortex).",
                            "Temporal lobe: hearing, memory and, in the dominant hemisphere, language comprehension (Wernicke's area).",
                            "Occipital lobe: vision, through the primary visual cortex at the back of the brain.",
                            "Damage to a lobe tends to produce characteristic problems, which is why lobe anatomy matters clinically.",
                        ),
                    },
                    {
                        "title": "Deep Brain Structures",
                        "description": "Thalamus, hypothalamus, basal ganglia, hippocampus and amygdala.",
                        "content": text(
                            "Beneath the cortex lie several structures with specialised roles.",
                            "Thalamus: the main relay station that sends sensory information to the cortex.",
                            "Hypothalamus: regulates body temperature, hunger, thirst, sleep and hormone release through the pituitary gland.",
                            "Basal ganglia: help initiate and regulate movement. In Parkinson disease, dopamine-producing neurons in the substantia nigra are lost.",
                            "Hippocampus: essential for forming new memories.",
                            "Amygdala: processes emotion, especially fear.",
                        ),
                    },
                ],
            },
            {
                "title": "Protection and Blood Supply",
                "description": "How the brain is protected and how it is nourished.",
                "lessons": [
                    {
                        "title": "Meninges and Cerebrospinal Fluid",
                        "description": "The three membranes around the brain and the fluid that cushions it.",
                        "content": text(
                            "The brain and spinal cord are wrapped in three membranes called the meninges: the dura mater (outer, tough), the arachnoid mater (middle) and the pia mater (inner, delicate).",
                            "Cerebrospinal fluid (CSF) fills the subarachnoid space and the ventricles. It cushions the brain and clears waste. It is made by the choroid plexus at about 500 mL per day, though only about 150 mL is present at any time.",
                            "CSF flows from the lateral ventricles to the third ventricle, through the cerebral aqueduct to the fourth ventricle, then into the subarachnoid space. It is absorbed back into the blood by arachnoid granulations.",
                            "If the flow is blocked, fluid builds up and causes hydrocephalus.",
                        ),
                    },
                    {
                        "title": "Blood Supply of the Brain",
                        "description": "The carotid and vertebral arteries and the circle of Willis.",
                        "content": text(
                            "The brain uses roughly 20 percent of the body's oxygen, so a steady blood supply is essential.",
                            "Two systems supply it. The anterior circulation comes from the two internal carotid arteries. The posterior circulation comes from the two vertebral arteries, which join to form the basilar artery.",
                            "The two systems connect at the base of the brain in the circle of Willis, which can help maintain flow if one vessel is blocked.",
                            "The main cortical arteries are the anterior cerebral (ACA), middle cerebral (MCA) and posterior cerebral (PCA) arteries. A stroke in each territory produces a different pattern of symptoms.",
                        ),
                    },
                ],
            },
        ],
    },
    {
        "title": "Cranial Nerves",
        "description": "A structured guide to the twelve cranial nerves: where they arise, what they do and how damage shows up clinically.",
        "category": "Neuroanatomy",
        "level": "Intermediate",
        "modules": [
            {
                "title": "Introduction to the Cranial Nerves",
                "description": "The twelve pairs and where they connect to the brain.",
                "lessons": [
                    {
                        "title": "The Twelve Cranial Nerves",
                        "description": "Names, numbers and whether each is sensory, motor or mixed.",
                        "content": text(
                            "There are twelve pairs of cranial nerves, numbered I to XII from front to back: I Olfactory, II Optic, III Oculomotor, IV Trochlear, V Trigeminal, VI Abducens, VII Facial, VIII Vestibulocochlear, IX Glossopharyngeal, X Vagus, XI Accessory, XII Hypoglossal.",
                            "Functionally, I, II and VIII are sensory. III, IV, VI, XI and XII are motor. V, VII, IX and X are mixed.",
                            "A classic mnemonic for the sensory (S), motor (M) and both (B) pattern is: Some Say Marry Money, But My Brother Says Big Brains Matter More.",
                        ),
                    },
                    {
                        "title": "Where They Leave the Brainstem",
                        "description": "A simple rule for remembering where each nerve attaches.",
                        "content": text(
                            "Cranial nerves I and II attach to the forebrain. The remaining ten attach to the brainstem.",
                            "The rule of 4: the midbrain carries 2 nerves (III and IV), the pons carries 4 (V, VI, VII and VIII), and the medulla carries 4 (IX, X, XI and XII). With the 2 forebrain nerves, that makes 12.",
                            "Nerve IV (trochlear) is unusual: it is the only cranial nerve that exits from the back of the brainstem, and its fibres cross to the opposite side.",
                        ),
                    },
                ],
            },
            {
                "title": "Sensory Nerves",
                "description": "Smell, vision, hearing, balance and facial sensation.",
                "lessons": [
                    {
                        "title": "Smell, Vision, Hearing and Balance",
                        "description": "Cranial nerves I, II and VIII.",
                        "content": text(
                            "CN I (olfactory) carries smell. Its fibres pass through the cribriform plate of the ethmoid bone, so head trauma can cause loss of smell (anosmia).",
                            "CN II (optic) carries vision. The pathway runs from the retina through the optic chiasm and optic tract to the lateral geniculate nucleus and then the visual cortex. It is tested with visual acuity, visual fields and the pupillary light reflex.",
                            "CN VIII (vestibulocochlear) has a cochlear part for hearing and a vestibular part for balance. Damage can cause hearing loss, tinnitus and vertigo. A vestibular schwannoma at the cerebellopontine angle is a classic cause.",
                        ),
                    },
                    {
                        "title": "The Trigeminal Nerve (CN V)",
                        "description": "Facial sensation and chewing.",
                        "content": text(
                            "The trigeminal nerve has three divisions: V1 (ophthalmic), V2 (maxillary) and V3 (mandibular). Together they carry sensation from the face, scalp, nasal cavity and mouth.",
                            "V3 also carries motor fibres to the muscles of mastication, which is why jaw clenching and chewing are part of the examination.",
                            "The sensory limb of the corneal reflex runs through V1.",
                            "Trigeminal neuralgia causes brief, severe, electric-shock facial pain. It is often linked to a blood vessel pressing on the nerve root, and carbamazepine is commonly used first-line.",
                        ),
                    },
                ],
            },
            {
                "title": "Motor and Mixed Nerves",
                "description": "Eye movements, the face, swallowing and the tongue.",
                "lessons": [
                    {
                        "title": "Nerves of Eye Movement",
                        "description": "Cranial nerves III, IV and VI.",
                        "content": text(
                            "Three nerves move the eyes. A handy rule is LR6 SO4 AO3: the lateral rectus is supplied by CN VI, the superior oblique by CN IV, and all the other extraocular muscles by CN III.",
                            "CN III (oculomotor) also lifts the upper eyelid and, through parasympathetic fibres, constricts the pupil. A CN III palsy gives a drooping eyelid, a dilated pupil and an eye turned down and out.",
                            "CN IV (trochlear) palsy causes vertical double vision, often with a head tilt.",
                            "CN VI (abducens) palsy means the eye cannot move outward, causing horizontal double vision.",
                        ),
                    },
                    {
                        "title": "Face, Swallowing and Tongue",
                        "description": "Cranial nerves VII, IX, X, XI and XII.",
                        "content": text(
                            "CN VII (facial) moves the muscles of facial expression and carries taste from the front two-thirds of the tongue. A lower motor neuron lesion such as Bell's palsy weakens the whole side of the face including the forehead. An upper motor neuron lesion spares the forehead.",
                            "CN IX (glossopharyngeal) carries taste from the back third of the tongue and sensation from the pharynx. It is the sensory limb of the gag reflex.",
                            "CN X (vagus) supplies the pharynx and larynx and gives parasympathetic control of the heart and gut. It is the motor limb of the gag reflex.",
                            "CN XI (accessory) supplies the sternocleidomastoid and trapezius muscles.",
                            "CN XII (hypoglossal) moves the tongue. When it is damaged, the tongue deviates toward the side of the lesion.",
                        ),
                    },
                ],
            },
        ],
    },
    {
        "title": "Neurophysiology Fundamentals",
        "description": "How neurons generate and transmit signals: membrane potentials, action potentials, synapses, pathways and reflexes.",
        "category": "Neurophysiology",
        "level": "Intermediate",
        "modules": [
            {
                "title": "The Neuron",
                "description": "Structure and electrical resting state of the neuron.",
                "lessons": [
                    {
                        "title": "Structure of a Neuron",
                        "description": "Dendrites, soma, axon and the supporting glial cells.",
                        "content": text(
                            "A neuron has dendrites that receive signals, a cell body (soma) that contains the nucleus, and an axon that conducts signals away. The action potential is initiated at the axon hillock.",
                            "Many axons are wrapped in myelin, made by oligodendrocytes in the central nervous system and Schwann cells in the peripheral nervous system. Gaps between myelin segments are called nodes of Ranvier.",
                            "Neurons are classified by shape: multipolar, bipolar and pseudounipolar.",
                            "Glial cells support neurons. Astrocytes maintain the chemical environment, microglia act as immune cells, oligodendrocytes make myelin, and ependymal cells line the ventricles.",
                        ),
                    },
                    {
                        "title": "Resting Membrane Potential",
                        "description": "Why a resting neuron sits at about -70 mV.",
                        "content": text(
                            "A resting neuron has a membrane potential of about -70 mV, meaning the inside is negative relative to the outside.",
                            "The Na+/K+ ATPase pump moves 3 sodium ions out and 2 potassium ions in, using ATP. This sets up concentration gradients.",
                            "At rest, the membrane is much more permeable to potassium than to sodium because of potassium leak channels. Potassium therefore leaves the cell, making the inside negative. The resting potential sits close to the potassium equilibrium potential (about -90 mV).",
                            "The sodium equilibrium potential is about +60 mV, so when sodium channels open, the membrane moves toward a positive value.",
                        ),
                    },
                ],
            },
            {
                "title": "Neural Signalling",
                "description": "How signals travel along and between neurons.",
                "lessons": [
                    {
                        "title": "The Action Potential",
                        "description": "The phases of the nerve impulse.",
                        "content": text(
                            "An action potential begins when a stimulus depolarises the membrane to threshold, about -55 mV.",
                            "Voltage-gated sodium channels open and sodium rushes in, producing a rapid depolarisation to about +30 to +40 mV. Sodium channels then inactivate and voltage-gated potassium channels open, so potassium flows out and the membrane repolarises. It often overshoots briefly (hyperpolarisation) before returning to rest.",
                            "The action potential is all-or-none: if threshold is reached, it fires at full size.",
                            "During the absolute refractory period, sodium channels are inactivated and no new action potential can start. This makes the impulse travel in one direction.",
                            "In myelinated axons, the impulse jumps from node to node (saltatory conduction), which is much faster.",
                        ),
                    },
                    {
                        "title": "Synaptic Transmission",
                        "description": "How neurons communicate across a synapse.",
                        "content": text(
                            "When an action potential reaches the presynaptic terminal, voltage-gated calcium channels open. Calcium entry makes vesicles fuse with the membrane and release neurotransmitter into the synaptic cleft.",
                            "The neurotransmitter binds receptors on the postsynaptic membrane. Excitatory transmitters such as glutamate cause an excitatory postsynaptic potential (EPSP). Inhibitory transmitters such as GABA and glycine cause an inhibitory postsynaptic potential (IPSP).",
                            "The postsynaptic neuron adds up its inputs over time and space. If the total reaches threshold at the axon hillock, it fires.",
                            "The signal ends when the transmitter is removed by reuptake, enzymatic breakdown (for example acetylcholinesterase) or diffusion.",
                        ),
                    },
                ],
            },
            {
                "title": "Pathways and Reflexes",
                "description": "How sensory and motor information travels through the nervous system.",
                "lessons": [
                    {
                        "title": "Sensory and Motor Pathways",
                        "description": "The main ascending and descending tracts.",
                        "content": text(
                            "The dorsal column-medial lemniscus pathway carries fine touch, vibration and proprioception. Its fibres cross to the opposite side in the medulla.",
                            "The spinothalamic tract carries pain and temperature. Its fibres cross to the opposite side in the spinal cord, close to where they enter.",
                            "The corticospinal tract carries voluntary movement commands from the motor cortex to the spinal cord. Most fibres cross in the medullary pyramids, so a lesion above the crossing causes weakness on the opposite side of the body.",
                            "Knowing where each pathway crosses explains why the location of a lesion predicts the pattern of symptoms.",
                        ),
                    },
                    {
                        "title": "Spinal Reflexes",
                        "description": "The reflex arc and the stretch reflex.",
                        "content": text(
                            "A reflex arc has five parts: a receptor, an afferent (sensory) neuron, an integration centre, an efferent (motor) neuron and an effector.",
                            "The stretch reflex, such as the knee jerk, is monosynaptic. Stretch activates muscle spindles. The Ia afferent fibre synapses directly on an alpha motor neuron in the spinal cord, and the muscle contracts. An interneuron relaxes the opposing muscle (reciprocal inhibition).",
                            "The withdrawal reflex is polysynaptic and pulls a limb away from pain.",
                            "Clinically, exaggerated reflexes (hyperreflexia) suggest an upper motor neuron lesion, while reduced or absent reflexes suggest a lower motor neuron lesion.",
                        ),
                    },
                ],
            },
        ],
    },
]


class Command(BaseCommand):
    help = "Create or update the sample courses, modules and lessons."

    @transaction.atomic
    def handle(self, *args, **options):
        lesson_total = 0
        for c in COURSES:
            course, _ = Course.objects.update_or_create(
                title=c["title"],
                defaults={
                    "description": c["description"],
                    "category": c["category"],
                    "level": c["level"],
                    "is_published": True,
                },
            )
            for m_order, m in enumerate(c["modules"], start=1):
                module, _ = Module.objects.update_or_create(
                    course=course,
                    title=m["title"],
                    defaults={"description": m["description"], "order": m_order},
                )
                for l_order, l in enumerate(m["lessons"], start=1):
                    Lesson.objects.update_or_create(
                        module=module,
                        title=l["title"],
                        defaults={
                            "description": l["description"],
                            "content": l["content"],
                            "order": l_order,
                            "is_published": True,
                        },
                    )
                    lesson_total += 1
            self.stdout.write(self.style.SUCCESS(f"Course ready: {course.title}"))
        self.stdout.write(self.style.SUCCESS(f"Done. {lesson_total} lessons loaded."))