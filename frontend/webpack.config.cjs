const path = require('path');
const HtmlWebpackPlugin = require('html-webpack-plugin');
const webpack = require('webpack');
const dotenv = require('dotenv');

// Load environment variables from .env file
const dotenvResult = dotenv.config({ path: path.resolve(__dirname, '.env') });
const envVars = dotenvResult.parsed || {};

module.exports = (env, argv) => {
  const isDevelopment = argv.mode === 'development';

  return {
    entry: './src/main.tsx',

    resolve: {
      extensions: ['.tsx', '.ts', '.jsx', '.js'],
    },

    module: {
      rules: [
        {
          test: /\.(ts|tsx)$/,
          use: 'ts-loader',
          exclude: /node_modules/,
        },
        {
          test: /\.css$/,
          use: ['style-loader', 'css-loader'],
        },
        {
          test: /\.(png|svg|jpg|jpeg|gif)$/i,
          type: 'asset/resource',
        },
      ],
    },

    plugins: [
      new HtmlWebpackPlugin({
        template: './index.html',
      }),
      new webpack.DefinePlugin({
        'process.env.REACT_APP_API_ENDPOINT': JSON.stringify(
          envVars.REACT_APP_API_ENDPOINT ||
            process.env.REACT_APP_API_ENDPOINT ||
            'http://localhost:8000'
        ),
        'process.env.REACT_APP_EXPERIMENT_ID': JSON.stringify(
          envVars.REACT_APP_EXPERIMENT_ID ||
            process.env.REACT_APP_EXPERIMENT_ID ||
            'exp-0b52459a'
        ),
      }),
    ],

    output: {
      filename: isDevelopment ? '[name].js' : '[name].[contenthash].js',
      chunkFilename: isDevelopment
        ? '[name].chunk.js'
        : '[name].[contenthash].chunk.js',
      path: path.resolve(__dirname, 'dist'),
      clean: true,
    },

    devServer: {
      port: 3000,
      hot: true,
      proxy: [
        {
          context: ['/api'],
          target: 'http://localhost:8000',
          changeOrigin: true,
        },
      ],
    },

    devtool: isDevelopment ? 'eval-source-map' : 'source-map',

    optimization: {
      splitChunks: {
        chunks: 'all',
        cacheGroups: {
          vendor: {
            test: /[\\/]node_modules[\\/]/,
            name: 'vendors',
            chunks: 'all',
          },
          react: {
            test: /[\\/]node_modules[\\/](react|react-dom)[\\/]/,
            name: 'react',
            chunks: 'all',
            priority: 20,
          },
        },
      },
      usedExports: true,
      sideEffects: false,
    },

    performance: {
      hints: isDevelopment ? false : 'warning',
      maxAssetSize: 500000,
      maxEntrypointSize: 500000,
    },
  };
};
