# Domain-Specific Architecture for Deep Neural Networks: Computation, Training and Inference

Prathmesh Gabhane  
BITS ID: 2025H1400103P  
MEL G624 Advanced VLSI Architectures, Assignment 3

## 1. Introduction and approach

A domain-specific architecture (DSA) is hardware shaped around one class of workload instead of general-purpose code. To design one, the first job is not circuit design but understanding the computation. For any domain I look at the same set of questions: what are the major operations at the macro level, how does data flow between those operations, what data type and number format suit the data best, and what buffers are needed to hold data as it passes between the macro blocks. Only after those are clear does it make sense to pick an instruction set and lay out the macro-level hardware. This report applies that lens to artificial-intelligence computation, which is the workload the assignment asks about and the biggest single driver of hardware accelerators today.

The networks behind modern AI are deep neural networks (DNNs). Convolutional neural networks (CNNs) are DNNs specialised for images, and the large language models built on the Transformer are DNNs specialised for sequences. All three are trained on large data sets and then used for inference. I first work out what computation they actually do, then describe a DSA that can run a variety of them, then look at training and inference separately, and finally argue whether one DSA or two is the better choice.

## 2. The computational structure of DNNs and CNNs

### 2.1 The neuron, the layer, and the multiply-accumulate

The basic unit of a DNN is the neuron. It takes several inputs, multiplies each by a weight, adds the results together with a bias, and passes the sum through a non-linear activation function. For one neuron,

   y = f( Σ wᵢ·xᵢ + b )

The core operation is the multiply-accumulate (MAC): multiply a weight by an input and add it to a running sum. A full layer is just many neurons sharing the same inputs, so a whole layer is a matrix of weights times a vector of inputs, y = f(W x + b). When inputs are processed in batches, the vector becomes a matrix and the layer becomes a matrix-by-matrix multiply. Figure 1(a) shows this.

### 2.2 Convolution and why it is also a matrix multiply

A convolutional layer slides a small filter across an input feature map and computes a MAC at every position:

   Output[m, n] = Σ Σ Input[m+i, n+j] · Filter[i, j]

This looks different from a layer of neurons, but it is not. If each sliding window is copied out as a column of a matrix (a step called im2col), the convolution becomes an ordinary matrix multiply between the patch matrix and the filter matrix, as shown in Figure 1(b). So convolution, like the fully-connected layer, reduces to dense matrix multiplication, usually written GEMM (general matrix multiply).

![Figure 1. The computation of DNNs and CNNs reduces to dense matrix multiply (GEMM) built from multiply-accumulate (MAC) operations. (a) a neuron and a fully-connected layer; (b) a convolution lowered to a matrix multiply by im2col.](figures/fig1_compute.png){width=6.4in}

### 2.3 The remaining operators

Around the matrix multiplies sit a handful of lighter operations: the activation function (ReLU, GELU), pooling in CNNs, normalisation (batch or layer normalisation), and, in Transformers, the softmax. The Transformer's attention block is itself built from matrix multiplies and a softmax,

   Attention(Q, K, V) = softmax( Q Kᵀ / √dₖ ) V

so even large language models rest on the same GEMM kernel. These extra operations touch a lot of data but do little arithmetic per element, so they are limited by memory bandwidth rather than by compute.

### 2.4 What this means for the hardware

Table 1 lists the operations and where they run. The important observation is that the great majority of the arithmetic, usually well over ninety percent, is matrix multiply, while everything else is cheap element-wise or vector work. A machine that can do dense matrix multiply very fast, and has a flexible vector unit for the rest, can run essentially any DNN.

| Operation | Where it appears | Runs on | Nature |
|---|---|---|---|
| Matrix multiply (GEMM) | fully-connected layers, convolution (via im2col), attention | MAC / PE array | compute-bound, heavy data reuse |
| Convolution | CNN feature extraction | MAC array (as GEMM) | compute-bound |
| Activation (ReLU, GELU) | after most layers | vector / special-function unit | memory-bound |
| Normalisation | between layers | vector / special-function unit | memory-bound |
| Pooling | CNNs | vector / special-function unit | memory-bound |
| Softmax | attention, output layer | vector / special-function unit | memory-bound |

Table 1. The operation mix. Nearly all of the arithmetic is matrix multiply; the rest is light vector work.

Because the different networks all reduce to the same few kernels, I would not build fixed wiring for one network. I would build one programmable engine around a large matrix-multiply array and a vector unit, and let software map each network onto it. Variety is handled by programmability, not by new silicon. That engine is the DSA described next.

## 3. The macro-level DSA: dataflow, data types, buffers and ISA

Figure 2 shows the macro-level architecture. The heart of the chip is a large array of MAC units, drawn as a systolic array, that performs the matrix multiplies. Wide accumulators below it hold the running sums at higher precision. To one side is a vector / special-function unit that applies activations, normalisation, pooling and softmax. On-chip SRAM buffers hold the weights and the activations, a DMA engine moves data to and from off-chip HBM or DRAM, and a small control core issues the instructions.

![Figure 2. Macro-level block diagram of a DNN domain-specific architecture: a matrix-multiply (MAC) array with accumulators, a vector / special-function unit, on-chip weight and activation buffers, DMA to off-chip memory, and a control core.](figures/fig2_dsa.png){width=6.1in}

**Dataflow between the macros.** The limit on a DNN accelerator is almost never the number of multipliers; it is feeding them with data. Moving a number from off-chip memory costs far more energy than multiplying it, so the architecture is organised around reuse: fetch a value once and use it in as many MACs as possible before discarding it. The systolic array in Figure 3 does exactly this. Weights are pre-loaded into the cells and held there (weight-stationary), activations stream in from the left and move across one step per clock, and partial sums accumulate down the columns. Each weight is reused across a whole stream of inputs, and data flows cell to cell on-chip instead of being re-fetched from memory. Output-stationary and row-stationary dataflows make the opposite trade-off (keeping partial sums or input rows in place); the right choice depends on layer shapes, which is another reason to keep the engine programmable.

![Figure 3. Weight-stationary systolic MAC array. Weights stay in the cells, activations stream through, and partial sums accumulate down the columns, so each value fetched from memory is reused many times on-chip.](figures/fig3_systolic.png){width=4.6in}

**Data type and representation.** The best number format is the smallest one that still trains or runs the network accurately, because narrower numbers mean more MACs per unit of silicon, less memory, and less energy moved per operation. Table 2 lists the common formats. The key idea is that range and precision can be traded separately: training needs wide dynamic range (so BF16, which keeps FP32's exponent, works well) and accumulates in FP32 to avoid drift, while inference tolerates 8-bit integers once the network has been quantised.

| Format | Bits | Typical use | Why |
|---|---|---|---|
| FP32 | 32 | accumulation, master copy of weights | full range and precision |
| TF32 / BF16 | 19 / 16 | training compute | keeps FP32 range, less precision is fine |
| FP16 | 16 | training compute | more precision, less range (needs loss scaling) |
| FP8 | 8 | recent training, inference | highest throughput, needs careful scaling |
| INT8 | 8 | inference | 2-4x the density and energy efficiency; accuracy kept by quantisation |

Table 2. Number formats. Narrower is cheaper; the format is chosen as the smallest that preserves accuracy for the task.

**Buffers between the macros.** Three kinds of on-chip buffer keep the array busy: a weight buffer, an activation (or unified) buffer, and the accumulators. They are sized so the array never waits on memory, and they are double-buffered, meaning the DMA fills one half while the array consumes the other, so computation and data movement overlap. These buffers are the interconnection between the macros in Figure 2: the DMA fills them, the MAC array reads weights and activations from them, and the vector unit writes results back into them for the next layer.

**Instruction set.** Issuing one instruction per multiply would drown the chip in instruction overhead. Instead the DSA uses a small number of coarse, tensor-level instructions, for example "load these weights", "multiply these two matrices", "apply this activation", run by the scalar control core. A single instruction can set off thousands of MACs over many cycles, so the overhead of fetching and decoding it is spread thinly. This is a deliberately CISC-like tensor instruction set rather than a fine-grained RISC one, and it is the natural match for a workload whose basic unit of work is a whole matrix multiply.

## 4. Training: the process and how a DSA accelerates it

Training is how a network learns its weights. As Figure 4 shows, each step has three parts. First the forward pass runs the input through the network and, importantly, keeps the intermediate activations. Then a loss function measures how wrong the output is against the known answer. Then the backward pass works from the loss back towards the input, using the chain rule to find how much each weight contributed to the error; for a layer this gives a gradient of the form ∇W = δ · aᵀ, where δ is the error signal propagated back and a is the stored activation. Finally the weights are updated a small step against the gradient,

   W ← W − η·∇W

and the whole cycle repeats over millions of examples.

![Figure 4. Inference is a single forward pass; training adds a backward pass and a weight update, so it costs about three times the compute of inference and must also store activations, gradients and optimizer state.](figures/fig4_train_infer.png){width=6.4in}

Training is far heavier than inference for three reasons. The backward pass roughly doubles the matrix-multiply work on top of the forward pass, so training costs about three times the compute. Every activation from the forward pass must be stored until the backward pass consumes it, which is a large amount of memory. And optimisers such as Adam keep extra running statistics per weight, adding two more copies of the whole model. Training also needs the wider BF16/FP16 range and FP32 accumulation discussed above, because small gradients must not be lost.

A DSA accelerates training by attacking each of these. The matrix-multiply array provides the raw throughput for the three passes. Mixed-precision MACs (BF16 or FP16 inputs, FP32 accumulation) give both speed and numerical safety. Large HBM with very high bandwidth holds the activations, gradients and optimizer state and keeps the array fed. And because a single chip is not enough for a large model, a training DSA needs a fast chip-to-chip interconnect so many of them can work together, splitting the data or the model across devices and combining gradients between steps. For the training DSA I would therefore choose a flexible tensor instruction set that includes transpose and reduction operations (the backward pass needs transposed weights, and multi-chip training needs gradient reductions), a mixed-precision MAC array with wide FP32 accumulators, a large high-bandwidth memory, and scale-out links. Flexibility matters here because training methods keep changing.

## 5. Inference: the process and how a DSA accelerates it

Inference is just the forward pass of Figure 4 on a trained, fixed set of weights. There is no backward pass, no gradient, no optimizer state, and the activations can be thrown away as soon as the next layer has used them. What matters instead is latency (how fast a single answer comes back), throughput (answers per second), and above all energy per answer, because inference runs constantly and often on battery- or power-limited edge devices.

A DSA accelerates inference mainly by dropping precision. Once a network is trained, its weights and activations can usually be quantised to 8-bit integers with little loss of accuracy, and an INT8 MAC is far smaller and cheaper than a floating-point one, so the same silicon holds several times as many multipliers and spends several times less energy per operation. On top of that, the weight-stationary dataflow reuses the fixed weights heavily, the light operations (activation, pooling) can be fused directly into the datapath so results are not written out and read back, and the on-chip buffers can be small because only a little data is live at once. An inference DSA can therefore be a simpler, smaller, lower-power chip: an INT8 (or FP8) MAC array, modest buffers, fused vector operations, and no training-only hardware at all. This is what makes inference practical at the edge, where power, area and cost are tight.

## 6. One DSA for both, or a separate one for inference?

The datapath of a training accelerator and an inference accelerator is the same idea: a matrix-multiply array with a vector unit. So a single, programmable DSA can certainly do both jobs, and in a data centre one can be time-shared between training and serving. But the two use-cases pull the design in opposite directions, as Table 3 shows.

| Aspect | Training DSA | Inference DSA |
|---|---|---|
| Passes | forward + backward + update | forward only |
| Precision | BF16 / FP16 compute, FP32 accumulate | INT8 / FP8 |
| Memory | very large (activations, gradients, optimizer state) | small (weights + a little activation) |
| Bandwidth | very high (HBM) | moderate |
| Multi-chip interconnect | essential | usually none |
| First priority | throughput and flexibility | energy and cost per inference |
| Deployment | few units, centralised | huge numbers, cloud and edge |

Table 3. Training and inference ask for opposite trade-offs.

My view is that a single DSA is the right answer for training, but a separate, simpler DSA is more optimal for inference, for an economic reason as much as a technical one. Training a model happens a relatively small number of times and in a controlled data centre, where it is worth spending on a big, flexible, high-precision, high-bandwidth, multi-chip machine. Inference happens on an enormous scale: every query to a deployed model, often billions of times a day and on millions of edge devices. Every bit of precision, every watt and every rupee of cost in the inference chip is multiplied by that volume. Carrying the backward-pass hardware, the FP32 accumulators, the huge memory and the scale-out fabric into the inference device would waste all of it, since none of it is used at inference time. Stripping the inference DSA down to a low-precision array with small buffers and fused operations makes it dramatically cheaper and more energy-efficient at the task it actually does.

The sensible compromise, and the one real designs take, is to share the architecture family and the software stack but build two instances: a large training accelerator and a leaner, reduced-precision inference accelerator (right down to tiny edge versions). This keeps one programming model while letting each chip be optimal for its own job. So my answer to the assignment's question is: not a single DSA for both, but a common architecture specialised into a powerful training DSA and a separate, simpler, low-power inference DSA.

## 7. Conclusion

Working through the computation first makes the hardware choices fall out naturally. DNNs, CNNs and Transformers all reduce to dense matrix multiply built from multiply-accumulate operations, surrounded by a few memory-bound vector operations. That points directly to a DSA built around a large MAC array fed by carefully reused on-chip buffers, with a vector unit for the rest, a number format chosen as the smallest that stays accurate, and a coarse tensor instruction set so one instruction drives a whole matrix multiply. Training and inference run on the same datapath but want opposite trade-offs, so the best outcome is one architecture family built as two machines: a big, flexible, high-precision, scale-out DSA for training, and a lean, low-precision, low-power DSA for inference.
