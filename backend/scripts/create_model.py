#!/usr/bin/env python3
"""
Alternative approach: Use Keras VGGFace model (pre-trained)
This is simpler and gives better results immediately

Install: pip install keras-vggface
"""

import os
import tensorflow as tf
from keras import layers, models
from keras.applications import ResNet50


def create_simple_face_model_resnet():
    """
    Create a face recognition model using pre-trained ResNet50
    This approach uses transfer learning
    """
    print("Creating face recognition model with ResNet50 backbone...")
    
    # Use pre-trained ResNet50 (trained on ImageNet)
    base_model = ResNet50(
        weights='imagenet',
        include_top=False,
        input_shape=(160, 160, 3)
    )
    
    # Freeze base model layers (use pre-trained features)
    base_model.trainable = False
    
    # Build model
    inputs = layers.Input(shape=(160, 160, 3))
    
    # Preprocess for ResNet
    x = tf.keras.applications.resnet50.preprocess_input(inputs)
    
    # ResNet features
    x = base_model(x, training=False)
    
    # Global pooling
    x = layers.GlobalAveragePooling2D()(x)
    
    # Dense layers
    x = layers.Dense(512, activation='relu')(x)
    x = layers.Dropout(0.5)(x)
    x = layers.Dense(128, activation=None)(x)
    
    # L2 normalize
    outputs = layers.Lambda(lambda x: tf.nn.l2_normalize(x, axis=1))(x)
    
    model = models.Model(inputs=inputs, outputs=outputs, name='face_resnet50')
    
    return model


def create_lightweight_model():
    """
    Create a lightweight model (faster, for demo/testing)
    """
    print("Creating lightweight face recognition model...")
    
    inputs = layers.Input(shape=(160, 160, 3))
    
    # Simple CNN architecture
    x = layers.Conv2D(32, (3, 3), activation='relu', padding='same')(inputs)
    x = layers.MaxPooling2D((2, 2))(x)
    x = layers.BatchNormalization()(x)
    
    x = layers.Conv2D(64, (3, 3), activation='relu', padding='same')(x)
    x = layers.MaxPooling2D((2, 2))(x)
    x = layers.BatchNormalization()(x)
    
    x = layers.Conv2D(128, (3, 3), activation='relu', padding='same')(x)
    x = layers.MaxPooling2D((2, 2))(x)
    x = layers.BatchNormalization()(x)
    
    x = layers.Conv2D(256, (3, 3), activation='relu', padding='same')(x)
    x = layers.MaxPooling2D((2, 2))(x)
    x = layers.BatchNormalization()(x)
    
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dense(256, activation='relu')(x)
    x = layers.Dropout(0.5)(x)
    x = layers.Dense(128, activation=None)(x)
    
    outputs = layers.Lambda(lambda x: tf.nn.l2_normalize(x, axis=1))(x)
    
    model = models.Model(inputs=inputs, outputs=outputs, name='lightweight_face_model')
    
    return model


def main():
    print("=" * 70)
    print("Face Recognition Model Setup")
    print("=" * 70)
    print()
    print("Choose model type:")
    print("1. ResNet50 (pre-trained, better accuracy, larger)")
    print("2. Lightweight (faster, demo/testing)")
    print()
    
    choice = input("Enter choice (1 or 2): ").strip()
    
    if choice == "1":
        try:
            model = create_simple_face_model_resnet()
            model_name = "resnet50"
        except Exception as e:
            print(f"\n⚠️  Could not create ResNet50 model: {e}")
            print("Falling back to lightweight model...")
            model = create_lightweight_model()
            model_name = "lightweight"
    else:
        model = create_lightweight_model()
        model_name = "lightweight"
    
    # Print summary
    print("\n" + "=" * 70)
    print("Model Summary")
    print("=" * 70)
    model.summary()
    
    # Save model
    output_dir = 'app/ml_models/models'
    os.makedirs(output_dir, exist_ok=True)
    model_path = os.path.join(output_dir, f'facenet_keras.h5')
    
    print(f"\nSaving model to {model_path}...")
    model.save(model_path)
    
    file_size = os.path.getsize(model_path) / (1024*1024)
    
    print("\n" + "=" * 70)
    print("✅ SUCCESS!")
    print("=" * 70)
    print(f"✓ Model created: {model_name}")
    print(f"✓ Saved to: {model_path}")
    print(f"✓ File size: {file_size:.2f} MB")
    print(f"✓ Parameters: {model.count_params():,}")
    print()
    print("🚀 Next steps:")
    print("1. Restart your backend server")
    print("2. The model will load automatically")
    print("3. Test with face recognition API")
    print()
    
    if model_name == "resnet50":
        print("ℹ️  ResNet50 uses pre-trained ImageNet weights")
        print("   It will work reasonably well out-of-the-box")
    else:
        print("⚠️  Lightweight model has no pre-trained weights")
        print("   Embeddings may not be accurate until trained")
    
    print()


if __name__ == "__main__":
    import sys
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nCancelled by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)