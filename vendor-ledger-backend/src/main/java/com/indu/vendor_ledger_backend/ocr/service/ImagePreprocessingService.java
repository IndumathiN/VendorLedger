
package com.indu.vendor_ledger_backend.ocr.service;

import org.springframework.stereotype.Service;

import javax.imageio.ImageIO;
import java.awt.*;
import java.awt.image.BufferedImage;
import java.awt.image.ConvolveOp;
import java.awt.image.Kernel;
import java.io.File;
import java.io.IOException;

@Service
public class ImagePreprocessingService {

    public File preprocess(File inputFile) throws IOException {

        BufferedImage original = ImageIO.read(inputFile);

        if (original == null) {
            throw new IllegalArgumentException(
                    "Unsupported image format"
            );
        }

        int width = original.getWidth();
        int height = original.getHeight();

        // Step 1: Convert to grayscale and improve contrast
        BufferedImage grayscale =
                new BufferedImage(
                        width,
                        height,
                        BufferedImage.TYPE_BYTE_GRAY
                );

        Graphics2D graphics = grayscale.createGraphics();
        graphics.drawImage(original, 0, 0, null);
        graphics.dispose();

        // Step 2: Increase contrast
        BufferedImage enhanced =
                new BufferedImage(
                        width,
                        height,
                        BufferedImage.TYPE_BYTE_GRAY
                );

        for (int y = 0; y < height; y++) {
            for (int x = 0; x < width; x++) {

                int gray = grayscale.getRaster().getSample(
                        x, y, 0
                );

                int adjusted = (int) ((gray - 128) * 1.4 + 128);

                adjusted = Math.max(0, Math.min(255, adjusted));

                enhanced.getRaster().setSample(
                        x, y, 0, adjusted
                );
            }
        }

        // Step 3: Sharpen text
        float[] sharpenKernel = {
                0, -1, 0,
                -1, 5, -1,
                0, -1, 0
        };

        Kernel kernel = new Kernel(3, 3, sharpenKernel);

        ConvolveOp sharpen = new ConvolveOp(
                kernel,
                ConvolveOp.EDGE_NO_OP,
                null
        );

        BufferedImage sharpened = sharpen.filter(
                enhanced,
                null
        );

        // Step 4: Enlarge image 2 times
        int newWidth = width * 2;
        int newHeight = height * 2;

        BufferedImage resized = new BufferedImage(
                newWidth,
                newHeight,
                BufferedImage.TYPE_BYTE_GRAY
        );

        Graphics2D resizeGraphics = resized.createGraphics();

        resizeGraphics.setRenderingHint(
                RenderingHints.KEY_INTERPOLATION,
                RenderingHints.VALUE_INTERPOLATION_BICUBIC
        );

        resizeGraphics.drawImage(
                sharpened,
                0,
                0,
                newWidth,
                newHeight,
                null
        );

        resizeGraphics.dispose();

        // Step 5: Save processed image
        File outputFile = File.createTempFile(
                "processed-bill-",
                ".png"
        );

        ImageIO.write(resized, "png", outputFile);

        return outputFile;
    }
}

